from fastapi import APIRouter
from datetime import datetime, timedelta
from statistics import mean
from .db import connect

router=APIRouter(prefix='/api/intelligence',tags=['Facility Analytics & Intelligence'])
def _rows(q,p=()):
    with connect() as c:return [dict(r) for r in c.execute(q,p).fetchall()]

@router.get('/overview')
def overview():
    with connect() as c:
        energy=c.execute('SELECT COUNT(*) n,COALESCE(AVG(electricity_kwh),0) avg,COALESCE(SUM(electricity_kwh),0) total FROM readings').fetchone()
        assets=c.execute('SELECT COUNT(*) n FROM assets').fetchone()[0]
        work=c.execute("SELECT COUNT(*) n FROM work_orders WHERE status IN ('Open','In Progress')").fetchone()[0]
        rooms=c.execute('SELECT COUNT(*) n FROM occupancy_rooms').fetchone()[0]
        occ=c.execute('SELECT COALESCE(SUM(occupancy_count),0) n FROM (SELECT room_id,MAX(id) id FROM occupancy_records GROUP BY room_id) x JOIN occupancy_records o ON o.id=x.id').fetchone()[0]
        sec=c.execute("SELECT COUNT(*) n FROM security_alerts WHERE status='Open'").fetchone()[0]
        occ_alerts=c.execute("SELECT COUNT(*) n FROM occupancy_alerts WHERE status='Open'").fetchone()[0]
        overcrowded=c.execute('''SELECT COUNT(*) FROM (SELECT r.id,r.capacity,(SELECT occupancy_count FROM occupancy_records o WHERE o.room_id=r.id ORDER BY o.id DESC LIMIT 1) n FROM occupancy_rooms r) WHERE n>capacity''').fetchone()[0]
        cost=c.execute("SELECT COALESCE(SUM(amount),0) n FROM cost_expenses WHERE substr(expense_date,1,7)=?",(datetime.now().strftime('%Y-%m'),)).fetchone()[0]
        over=c.execute("SELECT COUNT(*) n FROM cost_budgets b LEFT JOIN cost_expenses e ON e.category=b.category AND substr(e.expense_date,1,7)=b.period WHERE b.period=? GROUP BY b.id HAVING COALESCE(SUM(e.amount),0)>b.budget_amount",(datetime.now().strftime('%Y-%m'),)).fetchall()
    health=max(0,min(100,round(96-min(20,work*2)-min(20,sec*4)-min(15,occ_alerts*3)-min(12,overcrowded*4)-min(15,len(over)*5))))
    return {'facility_health_score':health,'energy_readings':energy['n'],'average_energy_kwh':round(energy['avg'],2),'energy_total_kwh':round(energy['total'],2),'assets_monitored':assets,'open_work_orders':work,'rooms_monitored':rooms,'latest_occupancy':occ,'open_security_alerts':sec,'open_occupancy_alerts':occ_alerts,'overcrowded_rooms':overcrowded,'current_month_spend':round(cost,2),'over_budget_categories':len(over),'status':'Healthy' if health>=80 else ('Attention' if health>=60 else 'Critical'),'generated_at':datetime.now().isoformat(timespec='seconds')}

@router.get('/anomalies')
def anomalies():
    out=[]
    energy=_rows('SELECT * FROM readings ORDER BY recorded_at DESC LIMIT 300')
    if energy:
        avg=mean(x['electricity_kwh'] for x in energy)
        for x in energy:
            if x['electricity_kwh']>avg*1.55:out.append({'source':'Energy','severity':'High' if x['electricity_kwh']>avg*1.9 else 'Medium','title':'Unusual electricity consumption','detail':f"{x['zone']} recorded {x['electricity_kwh']} kWh against sample mean {avg:.1f} kWh",'occurred_at':x['recorded_at']})
    for x in _rows("SELECT * FROM security_alerts WHERE status='Open'"):
        out.append({'source':'Security','severity':x['severity'],'title':x['title'],'detail':x['description'],'occurred_at':x['occurred_at']})
    for x in _rows("SELECT o.*,r.room_name FROM occupancy_alerts o JOIN occupancy_rooms r ON r.id=o.room_id WHERE o.status='Open'"):
        out.append({'source':'Occupancy','severity':x['severity'],'title':'Occupancy capacity alert','detail':f"{x['room_name']}: {x['message']}",'occurred_at':x['created_at']})
    for x in _rows('''SELECT a.id asset_id,a.name,t.recorded_at,t.temperature_c,t.vibration_mm_s FROM asset_telemetry t JOIN assets a ON a.id=t.asset_id WHERE t.id IN (SELECT MAX(id) FROM asset_telemetry GROUP BY asset_id)'''):
        if x['temperature_c']>70 or x['vibration_mm_s']>5:out.append({'source':'Maintenance','asset_id':x['asset_id'],'severity':'High','title':'Abnormal equipment telemetry','detail':f"{x['name']}: {x['temperature_c']}°C, vibration {x['vibration_mm_s']} mm/s",'occurred_at':x['recorded_at']})
    return sorted(out,key=lambda x:x.get('occurred_at',''),reverse=True)[:100]

@router.get('/forecasts')
def forecasts():
    with connect() as c:rows=c.execute("SELECT substr(recorded_at,1,10) day,AVG(electricity_kwh) value FROM readings GROUP BY day ORDER BY day DESC LIMIT 7").fetchall()
    vals=[x['value'] for x in reversed(rows)]; base=mean(vals) if vals else 0; trend=(vals[-1]-vals[0])/max(1,len(vals)-1) if len(vals)>1 else 0
    return {'method':'7-day moving-average plus linear trend (demo heuristic)','energy': [{'date':(datetime.now().date()+timedelta(days=i+1)).isoformat(),'predicted_kwh':round(max(0,base+trend*(i+1)),2)} for i in range(7)],'confidence':'Illustrative; not a trained forecasting model'}

@router.get('/recommendations')
def recommendations():
    o=overview(); rec=[]
    if o['open_security_alerts']:rec.append({'priority':'High','agent':'Security','recommendation':'Triage open security alerts and document incident outcomes.'})
    if o['open_work_orders']:rec.append({'priority':'High','agent':'Maintenance','recommendation':'Review open work orders and prioritize critical assets.'})
    if o['over_budget_categories']:rec.append({'priority':'High','agent':'Cost','recommendation':'Review categories currently exceeding approved budgets.'})
    rec += [{'priority':'Medium','agent':'Occupancy','recommendation':'Reallocate teams from underutilized rooms where operationally suitable.'},{'priority':'Medium','agent':'Energy','recommendation':'Compare after-hours utility demand with occupancy before adjusting schedules.'}]
    return rec
