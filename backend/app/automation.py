
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional
import hashlib
import json

from .db import connect


router = APIRouter(
    prefix="/api/automation",
    tags=["Alerts & Automation"]
)

ALERT_STATUSES = (
    "Open",
    "In Progress",
    "Resolved",
    "Closed"
)


class NotificationInput(BaseModel):
    channel: str = Field(
        pattern=r"^(Email|SMS|Teams|Slack|In-App)$"
    )
    recipient: str = Field(min_length=2, max_length=160)
    subject: str = Field(min_length=2, max_length=160)
    message: str = Field(min_length=2, max_length=2000)


class AlertStatusInput(BaseModel):
    source: str = Field(min_length=1, max_length=40)
    title: str = Field(min_length=1, max_length=200)
    detail: str = Field(default="", max_length=2000)
    occurred_at: str = Field(default="", max_length=80)
    status: str = Field(
        pattern=r"^(Open|In Progress|Resolved|Closed)$"
    )
    note: str = Field(default="", max_length=1000)


class EscalationInput(BaseModel):
    alert_id: Optional[int] = None
    source: Optional[str] = Field(default=None, max_length=40)
    title: Optional[str] = Field(default=None, max_length=200)
    detail: Optional[str] = Field(default="", max_length=2000)
    occurred_at: Optional[str] = Field(default="", max_length=80)

    escalate_to: str = Field(min_length=2, max_length=100)
    channel: str = Field(
        default="In-App",
        pattern=r"^(Email|SMS|Teams|Slack|In-App)$"
    )


def _columns(c, table_name):
    return {
        row["name"]
        for row in c.execute(
            f"PRAGMA table_info({table_name})"
        ).fetchall()
    }


def init_automation_db():
    with connect() as c:
        c.executescript("""
            CREATE TABLE IF NOT EXISTS alert_statuses(
                alert_key TEXT PRIMARY KEY,
                source TEXT NOT NULL,
                title TEXT NOT NULL,
                detail TEXT NOT NULL,
                occurred_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Open',
                note TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS notification_outbox(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel TEXT NOT NULL,
                recipient TEXT NOT NULL,
                subject TEXT NOT NULL,
                message TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Simulated',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS escalation_log(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alert_id INTEGER NOT NULL DEFAULT 0,
                escalate_to TEXT NOT NULL,
                channel TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Simulated',
                created_at TEXT NOT NULL
            );
        """)

        existing = _columns(c, "escalation_log")

        migrations = {
            "source": (
                "ALTER TABLE escalation_log "
                "ADD COLUMN source TEXT NOT NULL DEFAULT 'Security'"
            ),
            "alert_title": (
                "ALTER TABLE escalation_log "
                "ADD COLUMN alert_title TEXT NOT NULL DEFAULT ''"
            ),
            "alert_detail": (
                "ALTER TABLE escalation_log "
                "ADD COLUMN alert_detail TEXT NOT NULL DEFAULT ''"
            ),
            "occurred_at": (
                "ALTER TABLE escalation_log "
                "ADD COLUMN occurred_at TEXT NOT NULL DEFAULT ''"
            )
        }

        for column, sql in migrations.items():
            if column not in existing:
                c.execute(sql)

        c.execute("""
            UPDATE alert_statuses
            SET status = 'Closed'
            WHERE status = 'Dismissed'
        """)


def _alert_key(source, title, detail, occurred_at):
    raw = json.dumps(
        [source, title, detail, occurred_at],
        ensure_ascii=False,
        separators=(",", ":")
    )

    return hashlib.sha256(
        raw.encode("utf-8")
    ).hexdigest()


# ALERT STATUS APIs

@router.get("/alert-statuses")
def alert_statuses():
    with connect() as c:
        return [
            dict(row)
            for row in c.execute("""
                SELECT *
                FROM alert_statuses
                ORDER BY updated_at DESC
            """).fetchall()
        ]


@router.put("/alert-status")
def update_alert_status(p: AlertStatusInput):
    if p.status not in ALERT_STATUSES:
        raise HTTPException(
            status_code=400,
            detail="Invalid alert status."
        )

    key = _alert_key(
        p.source,
        p.title,
        p.detail,
        p.occurred_at
    )

    ts = datetime.now().isoformat(timespec="seconds")

    with connect() as c:
        c.execute("""
            INSERT INTO alert_statuses(
                alert_key, source, title, detail,
                occurred_at, status, note, updated_at
            )
            VALUES(?,?,?,?,?,?,?,?)

            ON CONFLICT(alert_key)
            DO UPDATE SET
                status = excluded.status,
                note = excluded.note,
                updated_at = excluded.updated_at
        """, (
            key,
            p.source,
            p.title,
            p.detail,
            p.occurred_at,
            p.status,
            p.note,
            ts
        ))

    return {
        "alert_key": key,
        "status": p.status,
        "updated_at": ts,
        "message": f"Alert status changed to {p.status}."
    }


# NOTIFICATION APIs

@router.get("/notifications")
def notifications():
    with connect() as c:
        return [
            dict(row)
            for row in c.execute("""
                SELECT *
                FROM notification_outbox
                ORDER BY id DESC
                LIMIT 200
            """).fetchall()
        ]


@router.post("/notifications")
def send_notification(p: NotificationInput):
    ts = datetime.now().isoformat(timespec="seconds")

    with connect() as c:
        cur = c.execute("""
            INSERT INTO notification_outbox(
                channel, recipient, subject,
                message, status, created_at
            )
            VALUES(?,?,?,?,?,?)
        """, (
            p.channel,
            p.recipient,
            p.subject,
            p.message,
            "Simulated - provider not connected",
            ts
        ))

    return {
        "id": cur.lastrowid,
        "status": "Simulated - provider not connected",
        "message": (
            "Notification saved to outbox; "
            "no external message was sent."
        )
    }


# ESCALATION API

@router.post("/escalate")
def escalate(p: EscalationInput):
    ts = datetime.now().isoformat(timespec="seconds")

    # Any agent alert can be escalated, even when detail is blank.
    if p.source and p.title:
        source = p.source
        title = p.title
        detail = p.detail or ""
        occurred_at = p.occurred_at or ""
        alert_id = p.alert_id or 0

    # Backward compatibility for old Security-only requests.
    elif p.alert_id is not None:
        with connect() as c:
            alert = c.execute("""
                SELECT id, title, description
                FROM security_alerts
                WHERE id=?
            """, (p.alert_id,)).fetchone()

        if not alert:
            raise HTTPException(
                status_code=404,
                detail="Security alert not found."
            )

        alert_id = alert["id"]
        source = "Security"
        title = alert["title"]
        detail = alert["description"] or ""
        occurred_at = ""

    else:
        raise HTTPException(
            status_code=400,
            detail="Source and alert title are required."
        )

    with connect() as c:
        cur = c.execute("""
            INSERT INTO escalation_log(
                alert_id, escalate_to, channel,
                status, created_at, source,
                alert_title, alert_detail, occurred_at
            )
            VALUES(?,?,?,?,?,?,?,?,?)
        """, (
            alert_id,
            p.escalate_to,
            p.channel,
            "Simulated",
            ts,
            source,
            title,
            detail,
            occurred_at
        ))

        c.execute("""
            INSERT INTO notification_outbox(
                channel, recipient, subject,
                message, status, created_at
            )
            VALUES(?,?,?,?,?,?)
        """, (
            p.channel,
            p.escalate_to,
            f"Escalation: {title}",
            f"Source: {source}\n{detail}",
            "Simulated - provider not connected",
            ts
        ))

    return {
        "id": cur.lastrowid,
        "alert_id": alert_id,
        "source": source,
        "title": title,
        "escalate_to": p.escalate_to,
        "channel": p.channel,
        "status": "Simulated",
        "created_at": ts,
        "message": (
            f"{source} alert successfully recorded "
            f"for escalation to {p.escalate_to}."
        )
    }


# ESCALATION HISTORY

@router.get("/escalations")
def escalations():
    with connect() as c:
        return [
            dict(row)
            for row in c.execute("""
                SELECT *
                FROM escalation_log
                ORDER BY id DESC
                LIMIT 200
            """).fetchall()
        ]


# AUTOMATIC MAINTENANCE WORK ORDER

@router.post("/maintenance-ticket/{asset_id}")
def maintenance_ticket(asset_id: int):
    with connect() as c:
        asset = c.execute("""
            SELECT *
            FROM assets
            WHERE id=?
        """, (asset_id,)).fetchone()

        if not asset:
            raise HTTPException(
                status_code=404,
                detail="Asset not found."
            )

        code = (
            f"AUTO-WO-"
            f"{datetime.now().strftime('%y%m%d%H%M%S')}"
        )

        cur = c.execute("""
            INSERT INTO work_orders(
                order_code, asset_id, title,
                description, priority, status,
                assigned_to, due_date, created_at
            )
            VALUES(?,?,?,?,?,?,?,?,?)
        """, (
            code,
            asset_id,
            f"Automated inspection - {asset['name']}",
            (
                "Generated by FacilityOps automation "
                "workflow. Verify before dispatch."
            ),
            "Medium",
            "Open",
            "Maintenance Team",
            datetime.now().date().isoformat(),
            datetime.now().isoformat(timespec="seconds")
        ))

    return {
        "id": cur.lastrowid,
        "order_code": code,
        "message": "Demo maintenance work order created."
    }
