from datetime import datetime, timedelta
from typing import Optional, Literal
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from .db import connect

router = APIRouter(prefix="/api/security", tags=["Security Agent"])

class AccessEventInput(BaseModel):
    person_label: str = Field(min_length=2, max_length=100)
    badge_id: str = Field(min_length=2, max_length=60)
    location: str = Field(min_length=2, max_length=100)
    event_type: Literal["Entry", "Exit"] = "Entry"
    decision: Literal["Granted", "Denied"] = "Granted"
    note: str = Field(default="", max_length=500)

class CCTVEventInput(BaseModel):
    camera_id: str = Field(min_length=2, max_length=60)
    location: str = Field(min_length=2, max_length=100)
    event_type: Literal["Motion", "Tailgating", "Loitering", "Restricted-zone presence", "Unattended object"]
    severity: Literal["Low", "Medium", "High", "Critical"] = "Medium"
    description: str = Field(min_length=5, max_length=600)
    person_label: Optional[str] = Field(default=None, max_length=100)

class IncidentUpdate(BaseModel):
    status: Literal["Open", "Investigating", "Resolved", "False Positive"]
    assigned_to: Optional[str] = Field(default=None, max_length=100)
    investigation_notes: Optional[str] = Field(default=None, max_length=2000)


def init_security_db():
    with connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS security_access_events (
          id INTEGER PRIMARY KEY AUTOINCREMENT, occurred_at TEXT NOT NULL,
          person_label TEXT NOT NULL, badge_id TEXT NOT NULL, location TEXT NOT NULL,
          event_type TEXT NOT NULL, decision TEXT NOT NULL, note TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS security_cctv_events (
          id INTEGER PRIMARY KEY AUTOINCREMENT, occurred_at TEXT NOT NULL,
          camera_id TEXT NOT NULL, location TEXT NOT NULL, event_type TEXT NOT NULL,
          severity TEXT NOT NULL, description TEXT NOT NULL, person_label TEXT
        );
        CREATE TABLE IF NOT EXISTS security_alerts (
          id INTEGER PRIMARY KEY AUTOINCREMENT, alert_code TEXT NOT NULL UNIQUE,
          occurred_at TEXT NOT NULL, source TEXT NOT NULL, severity TEXT NOT NULL,
          title TEXT NOT NULL, description TEXT NOT NULL, location TEXT NOT NULL,
          person_label TEXT, status TEXT NOT NULL DEFAULT 'Open', assigned_to TEXT NOT NULL DEFAULT 'Unassigned',
          investigation_notes TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS security_movements (
          id INTEGER PRIMARY KEY AUTOINCREMENT, occurred_at TEXT NOT NULL,
          person_label TEXT NOT NULL, location TEXT NOT NULL, movement_type TEXT NOT NULL,
          source TEXT NOT NULL
        );
        """)
        if con.execute("SELECT COUNT(*) FROM security_access_events").fetchone()[0] == 0:
            now = datetime.now()
            samples = [
              ("Alex Morgan","EMP-1042","Main Entrance","Entry","Granted","Employee badge accepted"),
              ("Visitor 018","VIS-0018","Reception","Entry","Granted","Visitor pass issued"),
              ("Unknown User","BADGE-UNKNOWN","Server Room","Entry","Denied","Badge not recognized"),
              ("Priya Shah","EMP-1088","Floor 2","Entry","Granted","Employee badge accepted"),
              ("Visitor 018","VIS-0018","Meeting Room A","Entry","Granted","Escorted visitor movement"),
            ]
            for i, item in enumerate(samples):
                ts = (now - timedelta(minutes=(len(samples)-i)*17)).isoformat(timespec="seconds")
                con.execute("INSERT INTO security_access_events(occurred_at,person_label,badge_id,location,event_type,decision,note) VALUES(?,?,?,?,?,?,?)", (ts,*item))
                con.execute("INSERT INTO security_movements(occurred_at,person_label,location,movement_type,source) VALUES(?,?,?,?,?)", (ts,item[0],item[2],item[3],"Access control"))
            _create_alert(con,"Access Control","High","Unauthorized access attempt","Unrecognized badge was denied at a restricted location.","Server Room","Unknown User")


def _create_alert(con, source, severity, title, description, location, person_label=None):
    stamp = datetime.now().isoformat(timespec="seconds")
    code = f"SEC-{datetime.now().strftime('%y%m%d%H%M%S%f')[-10:]}"
    cur = con.execute("INSERT INTO security_alerts(alert_code,occurred_at,source,severity,title,description,location,person_label) VALUES(?,?,?,?,?,?,?,?)", (code,stamp,source,severity,title,description,location,person_label))
    return cur.lastrowid


def _dicts(query, params=()):
    with connect() as con:
        return [dict(r) for r in con.execute(query, params).fetchall()]

@router.get("/overview")
def security_overview():
    with connect() as con:
        access = con.execute("SELECT COUNT(*) FROM security_access_events").fetchone()[0]
        denied = con.execute("SELECT COUNT(*) FROM security_access_events WHERE decision='Denied'").fetchone()[0]
        cctv = con.execute("SELECT COUNT(*) FROM security_cctv_events").fetchone()[0]
        alerts = con.execute("SELECT COUNT(*) FROM security_alerts WHERE status='Open'").fetchone()[0]
        incidents = con.execute("SELECT COUNT(*) FROM security_alerts WHERE status IN ('Open','Investigating')").fetchone()[0]
        visitors = con.execute("SELECT COUNT(DISTINCT person_label) FROM security_movements WHERE person_label LIKE 'Visitor%'").fetchone()[0]
    return {"access_events":access,"denied_attempts":denied,"cctv_events":cctv,"open_alerts":alerts,"active_incidents":incidents,"visitors_tracked":visitors}

@router.get("/access/events")
def access_events(limit: int = Query(100, ge=1, le=500), decision: Optional[Literal["Granted","Denied"]] = None):
    q="SELECT * FROM security_access_events"; p=[]
    if decision: q += " WHERE decision=?"; p.append(decision)
    q += " ORDER BY occurred_at DESC LIMIT ?"; p.append(limit)
    return _dicts(q,p)

@router.post("/access/events")
def create_access_event(payload: AccessEventInput):
    ts=datetime.now().isoformat(timespec="seconds")
    with connect() as con:
        cur=con.execute("INSERT INTO security_access_events(occurred_at,person_label,badge_id,location,event_type,decision,note) VALUES(?,?,?,?,?,?,?)",(ts,payload.person_label,payload.badge_id,payload.location,payload.event_type,payload.decision,payload.note))
        con.execute("INSERT INTO security_movements(occurred_at,person_label,location,movement_type,source) VALUES(?,?,?,?,?)",(ts,payload.person_label,payload.location,payload.event_type,"Access control"))
        alert_id=None
        if payload.decision == "Denied":
            alert_id=_create_alert(con,"Access Control","High","Unauthorized access attempt",payload.note or f"Access denied for badge {payload.badge_id}.",payload.location,payload.person_label)
    return {"id":cur.lastrowid,"occurred_at":ts,"alert_id":alert_id,"message":"Access event recorded"}

@router.get("/cctv/events")
def cctv_events(limit:int=Query(100,ge=1,le=500)):
    return _dicts("SELECT * FROM security_cctv_events ORDER BY occurred_at DESC LIMIT ?",(limit,))

@router.post("/cctv/events")
def create_cctv_event(payload:CCTVEventInput):
    ts=datetime.now().isoformat(timespec="seconds")
    with connect() as con:
        cur=con.execute("INSERT INTO security_cctv_events(occurred_at,camera_id,location,event_type,severity,description,person_label) VALUES(?,?,?,?,?,?,?)",(ts,payload.camera_id,payload.location,payload.event_type,payload.severity,payload.description,payload.person_label))
        con.execute("INSERT INTO security_movements(occurred_at,person_label,location,movement_type,source) VALUES(?,?,?,?,?)",(ts,payload.person_label or "Unidentified",payload.location,payload.event_type,"CCTV simulator"))
        alert_id=None
        if payload.severity in ("High","Critical") or payload.event_type in ("Tailgating","Restricted-zone presence","Unattended object"):
            alert_id=_create_alert(con,"CCTV Simulator",payload.severity,payload.event_type,payload.description,payload.location,payload.person_label)
    return {"id":cur.lastrowid,"occurred_at":ts,"alert_id":alert_id,"message":"Simulated CCTV event analyzed and recorded"}

@router.get("/movements")
def movements(person_label:Optional[str]=None, limit:int=Query(200,ge=1,le=1000)):
    if person_label:
        return _dicts("SELECT * FROM security_movements WHERE person_label=? ORDER BY occurred_at DESC LIMIT ?",(person_label,limit))
    return _dicts("SELECT * FROM security_movements ORDER BY occurred_at DESC LIMIT ?",(limit,))

@router.get("/alerts")
def security_alerts(status:Optional[Literal["Open","Investigating","Resolved","False Positive"]]=None):
    if status: return _dicts("SELECT * FROM security_alerts WHERE status=? ORDER BY occurred_at DESC",(status,))
    return _dicts("SELECT * FROM security_alerts ORDER BY occurred_at DESC")

@router.patch("/alerts/{alert_id}")
def update_security_alert(alert_id:int,payload:IncidentUpdate):
    with connect() as con:
        cur=con.execute("UPDATE security_alerts SET status=?,assigned_to=COALESCE(?,assigned_to),investigation_notes=COALESCE(?,investigation_notes) WHERE id=?",(payload.status,payload.assigned_to,payload.investigation_notes,alert_id))
        if not cur.rowcount: raise HTTPException(404,"Security alert not found")
    return {"message":"Incident record updated","id":alert_id}

@router.get("/incidents/{alert_id}")
def incident_detail(alert_id:int):
    data=_dicts("SELECT * FROM security_alerts WHERE id=?",(alert_id,))
    if not data: raise HTTPException(404,"Incident not found")
    item=data[0]
    item["related_access_events"]=_dicts("SELECT * FROM security_access_events WHERE location=? AND occurred_at>=? ORDER BY occurred_at DESC",(item["location"],(datetime.fromisoformat(item["occurred_at"])-timedelta(hours=4)).isoformat(timespec="seconds")))
    item["related_cctv_events"]=_dicts("SELECT * FROM security_cctv_events WHERE location=? AND occurred_at>=? ORDER BY occurred_at DESC",(item["location"],(datetime.fromisoformat(item["occurred_at"])-timedelta(hours=4)).isoformat(timespec="seconds")))
    item["movement_history"]=_dicts("SELECT * FROM security_movements WHERE location=? AND occurred_at>=? ORDER BY occurred_at DESC",(item["location"],(datetime.fromisoformat(item["occurred_at"])-timedelta(hours=4)).isoformat(timespec="seconds")))
    return item
