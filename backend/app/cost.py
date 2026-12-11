from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from datetime import datetime, date
from statistics import mean
from .db import connect

router = APIRouter(prefix='/api/cost', tags=['Cost Optimization Agent'])

class ExpenseInput(BaseModel):
    category: str = Field(min_length=2, max_length=60)
    description: str = Field(min_length=3, max_length=180)
    amount: float = Field(gt=0, le=100000000)
    vendor_id: int | None = None
    expense_date: str = Field(default_factory=lambda: date.today().isoformat())
    cost_center: str = Field(default='Facilities', max_length=80)

class BudgetInput(BaseModel):
    category: str = Field(min_length=2, max_length=60)
    period: str = Field(default_factory=lambda: date.today().strftime('%Y-%m'))
    budget_amount: float = Field(gt=0, le=1000000000)

class VendorInput(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    service: str = Field(min_length=2, max_length=100)
    monthly_cost: float = Field(ge=0, le=100000000)
    rating: float = Field(ge=0, le=5, default=3.5)
    active: bool = True

class VendorUpdate(BaseModel):
    active: bool
    monthly_cost: float = Field(ge=0, le=100000000)


def init_cost_db():
    with connect() as con:
        con.executescript('''
        CREATE TABLE IF NOT EXISTS cost_vendors(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,service TEXT NOT NULL,monthly_cost REAL NOT NULL,rating REAL NOT NULL,active INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE IF NOT EXISTS cost_expenses(id INTEGER PRIMARY KEY AUTOINCREMENT,category TEXT NOT NULL,description TEXT NOT NULL,amount REAL NOT NULL,vendor_id INTEGER,expense_date TEXT NOT NULL,cost_center TEXT NOT NULL,created_at TEXT NOT NULL,FOREIGN KEY(vendor_id) REFERENCES cost_vendors(id));
        CREATE TABLE IF NOT EXISTS cost_budgets(id INTEGER PRIMARY KEY AUTOINCREMENT,category TEXT NOT NULL,period TEXT NOT NULL,budget_amount REAL NOT NULL,UNIQUE(category,period));
        ''')
        if con.execute('SELECT COUNT(*) FROM cost_vendors').fetchone()[0] == 0:
            vendors=[('Apex Facilities','Cleaning',42000,4.2,1),('CoolAir Services','HVAC',68000,4.0,1),('BrightLite Energy','Lighting',28500,3.8,1),('Metro Secure','Security',52000,4.4,1),('RapidFix Engineering','Maintenance',61000,3.6,1)]
            con.executemany('INSERT INTO cost_vendors(name,service,monthly_cost,rating,active) VALUES(?,?,?,?,?)',vendors)
        if con.execute('SELECT COUNT(*) FROM cost_expenses').fetchone()[0] == 0:
            now=date.today().replace(day=1).isoformat(); stamp=datetime.now().isoformat(timespec='seconds')
            samples=[('Utilities','Electricity and water',118000,None),('Maintenance','Preventive maintenance',61500,5),('Cleaning','Cleaning contract',42000,1),('HVAC','HVAC servicing',68000,2),('Security','Security services',52000,4),('Lighting','Lighting supplies',28500,3)]
            con.executemany('INSERT INTO cost_expenses(category,description,amount,vendor_id,expense_date,cost_center,created_at) VALUES(?,?,?,?,?,?,?)',[(c,d,a,v,now,'Facilities',stamp) for c,d,a,v in samples])
        period=date.today().strftime('%Y-%m')
        for category,amount in [('Utilities',140000),('Maintenance',80000),('Cleaning',50000),('HVAC',75000),('Security',60000),('Lighting',40000)]:
            con.execute('INSERT OR IGNORE INTO cost_budgets(category,period,budget_amount) VALUES(?,?,?)',(category,period,amount))

def _rows(q,p=()):
    with connect() as con:return [dict(r) for r in con.execute(q,p).fetchall()]

@router.get('/overview')
def overview(period:str|None=None):
    period=period or date.today().strftime('%Y-%m')
    with connect() as con:
        spent=con.execute('SELECT COALESCE(SUM(amount),0) FROM cost_expenses WHERE substr(expense_date,1,7)=?',(period,)).fetchone()[0]
        budget=con.execute('SELECT COALESCE(SUM(budget_amount),0) FROM cost_budgets WHERE period=?',(period,)).fetchone()[0]
        cats=con.execute('''SELECT b.category,b.budget_amount,COALESCE(SUM(e.amount),0) actual FROM cost_budgets b LEFT JOIN cost_expenses e ON e.category=b.category AND substr(e.expense_date,1,7)=b.period WHERE b.period=? GROUP BY b.id''',(period,)).fetchall()
        active=con.execute('SELECT COUNT(*) FROM cost_vendors WHERE active=1').fetchone()[0]
    over=sum(max(0,r['actual']-r['budget_amount']) for r in cats)
    return {'period':period,'actual_spend':round(spent,2),'budget':round(budget,2),'remaining_budget':round(budget-spent,2),'budget_utilization_pct':round(spent/budget*100,1) if budget else 0,'over_budget_categories':sum(r['actual']>r['budget_amount'] for r in cats),'potential_savings':round(over,2),'active_vendors':active}

@router.get('/expenses')
def expenses(limit:int=Query(200,ge=1,le=1000),period:str|None=None):
    q='SELECT e.*,v.name vendor_name FROM cost_expenses e LEFT JOIN cost_vendors v ON v.id=e.vendor_id'; p=[]
    if period:q+=' WHERE substr(e.expense_date,1,7)=?';p.append(period)
    q+=' ORDER BY e.expense_date DESC,e.id DESC LIMIT ?';p.append(limit)
    return _rows(q,p)

@router.post('/expenses')
def create_expense(payload:ExpenseInput):
    try: date.fromisoformat(payload.expense_date)
    except ValueError: raise HTTPException(400,'expense_date must be YYYY-MM-DD')
    with connect() as con:
        if payload.vendor_id and not con.execute('SELECT id FROM cost_vendors WHERE id=?',(payload.vendor_id,)).fetchone():raise HTTPException(404,'Vendor not found')
        cur=con.execute('INSERT INTO cost_expenses(category,description,amount,vendor_id,expense_date,cost_center,created_at) VALUES(?,?,?,?,?,?,?)',(payload.category,payload.description,payload.amount,payload.vendor_id,payload.expense_date,payload.cost_center,datetime.now().isoformat(timespec='seconds')))
    return {'id':cur.lastrowid,'message':'Expense recorded'}

@router.get('/budgets')
def budgets(period:str|None=None):
    period=period or date.today().strftime('%Y-%m')
    return _rows('''SELECT b.*,COALESCE(SUM(e.amount),0) actual,ROUND(CASE WHEN b.budget_amount>0 THEN 100.0*COALESCE(SUM(e.amount),0)/b.budget_amount ELSE 0 END,1) utilization_pct FROM cost_budgets b LEFT JOIN cost_expenses e ON e.category=b.category AND substr(e.expense_date,1,7)=b.period WHERE b.period=? GROUP BY b.id ORDER BY utilization_pct DESC''',(period,))

@router.post('/budgets')
def upsert_budget(payload:BudgetInput):
    try: datetime.strptime(payload.period,'%Y-%m')
    except ValueError: raise HTTPException(400,'period must be YYYY-MM')
    with connect() as con:con.execute('INSERT INTO cost_budgets(category,period,budget_amount) VALUES(?,?,?) ON CONFLICT(category,period) DO UPDATE SET budget_amount=excluded.budget_amount',(payload.category,payload.period,payload.budget_amount))
    return {'message':'Budget saved'}

@router.get('/vendors')
def vendors():return _rows('SELECT * FROM cost_vendors ORDER BY active DESC,monthly_cost DESC')

@router.post('/vendors')
def add_vendor(payload:VendorInput):
    with connect() as con:cur=con.execute('INSERT INTO cost_vendors(name,service,monthly_cost,rating,active) VALUES(?,?,?,?,?)',(payload.name,payload.service,payload.monthly_cost,payload.rating,int(payload.active)))
    return {'id':cur.lastrowid,'message':'Vendor added'}

@router.patch('/vendors/{vendor_id}')
def update_vendor(vendor_id:int,payload:VendorUpdate):
    with connect() as con:
        cur=con.execute('UPDATE cost_vendors SET active=?,monthly_cost=? WHERE id=?',(int(payload.active),payload.monthly_cost,vendor_id))
        if not cur.rowcount:raise HTTPException(404,'Vendor not found')
    return {'message':'Vendor updated'}

@router.get('/recommendations')
def recommendations():
    budgets_data=budgets(); vendors_data=vendors(); rec=[]
    for b in budgets_data:
        if b['utilization_pct']>=90:rec.append({'priority':'High','category':b['category'],'title':f"Review {b['category']} budget",'detail':f"Spend is at {b['utilization_pct']}% of the allocated budget.",'estimated_savings':round(max(0,b['actual']-b['budget_amount']*.9),2)})
    for v in vendors_data:
        peers=[x for x in vendors_data if x['service']==v['service'] and x['id']!=v['id'] and x['active']]
        if v['active'] and v['rating']<3.8:rec.append({'priority':'Medium','category':'Vendor','title':f"Review {v['name']} contract",'detail':'Vendor rating is below the demo review threshold; compare service levels and competing quotations.','estimated_savings':round(v['monthly_cost']*.05,2)})
    rec += [{'priority':'Medium','category':'Resource allocation','title':'Align HVAC service frequency with asset risk','detail':'Prioritize service visits for low-health assets and avoid uniform calendar servicing.','estimated_savings':12000.0},{'priority':'Low','category':'Utilities','title':'Compare utility usage against occupancy','detail':'Investigate after-hours utility consumption and idle-space schedules.','estimated_savings':8500.0}]
    return rec

@router.get('/roi')
def roi():
    rec=recommendations(); annual=sum(x['estimated_savings'] for x in rec)*12
    baseline=sum(x['monthly_cost'] for x in vendors() if x['active'])
    investment=baseline*.04
    return {'currency':'INR','estimated_monthly_savings':round(sum(x['estimated_savings'] for x in rec),2),'estimated_annual_savings':round(annual,2),'estimated_implementation_cost':round(investment,2),'estimated_annual_roi_pct':round((annual-investment*12)/(investment*12)*100,1) if investment else 0,'assumptions':'Illustrative planning estimates; validate vendor quotes, savings and implementation costs before decisions.'}
