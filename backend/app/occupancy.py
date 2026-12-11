
"""Occupancy Agent: simulated sensors, CSV imports and persistent analytics."""

import csv
import io
from datetime import datetime, timedelta
from statistics import mean
from random import Random

from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel, Field

from .db import connect

router = APIRouter(prefix="/api/occupancy", tags=["Occupancy Agent"])

ROOMS = [
    ("A-101", "Open Office A", "Floor 1", "Office", 60),
    ("A-102", "Meeting Room 1", "Floor 1", "Meeting", 12),
    ("A-103", "Meeting Room 2", "Floor 1", "Meeting", 10),
    ("B-201", "Open Office B", "Floor 2", "Office", 48),
    ("B-202", "Training Room", "Floor 2", "Training", 30),
    ("C-301", "Cafeteria", "Floor 3", "Common", 80),
    ("C-302", "Collaboration Hub", "Floor 3", "Common", 24),
    ("G-001", "Reception", "Ground", "Common", 20),
]


def init_occupancy_db():
    with connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS occupancy_rooms(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_code TEXT UNIQUE NOT NULL,
            room_name TEXT NOT NULL,
            floor TEXT NOT NULL,
            room_type TEXT NOT NULL,
            capacity INTEGER NOT NULL,
            enabled INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS occupancy_records(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_id INTEGER NOT NULL,
            occupancy_count INTEGER NOT NULL,
            recorded_at TEXT NOT NULL,
            source TEXT NOT NULL DEFAULT 'simulated_sensor',
            FOREIGN KEY(room_id) REFERENCES occupancy_rooms(id)
        );

        CREATE TABLE IF NOT EXISTS occupancy_alerts(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_id INTEGER NOT NULL,
            severity TEXT NOT NULL,
            message TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Open',
            created_at TEXT NOT NULL,
            FOREIGN KEY(room_id) REFERENCES occupancy_rooms(id)
        );

        CREATE TABLE IF NOT EXISTS workspace_allocations(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            request_name TEXT NOT NULL,
            people_count INTEGER NOT NULL,
            room_id INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'Allocated',
            created_at TEXT NOT NULL,
            FOREIGN KEY(room_id) REFERENCES occupancy_rooms(id)
        );

        CREATE TABLE IF NOT EXISTS access_events(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            badge_ref TEXT NOT NULL,
            person_label TEXT NOT NULL,
            room_id INTEGER NOT NULL,
            event_type TEXT NOT NULL,
            decision TEXT NOT NULL,
            reason TEXT NOT NULL DEFAULT '',
            occurred_at TEXT NOT NULL,
            FOREIGN KEY(room_id) REFERENCES occupancy_rooms(id)
        );
        """)

        # Backward-compatible migration:
        # Save the room capacity that was supplied with each CSV reading.
        columns = {
            row["name"]
            for row in con.execute(
                "PRAGMA table_info(occupancy_records)"
            ).fetchall()
        }

        if "capacity_snapshot" not in columns:
            con.execute("""
                ALTER TABLE occupancy_records
                ADD COLUMN capacity_snapshot INTEGER
            """)

        if con.execute(
            "SELECT COUNT(*) FROM occupancy_rooms"
        ).fetchone()[0] == 0:

            con.executemany("""
                INSERT INTO occupancy_rooms(
                    room_code, room_name, floor, room_type, capacity
                )
                VALUES(?,?,?,?,?)
            """, ROOMS)

            rng = Random(42)
            now = datetime.now()

            for day in range(13, -1, -1):
                for hour in range(7, 21, 2):
                    for room_id, room in enumerate(ROOMS, 1):
                        capacity = room[4]

                        factor = (
                            0.72 if 9 <= hour <= 17 else 0.18
                        ) if room[3] != "Common" else (
                            0.62 if 11 <= hour <= 19 else 0.12
                        )

                        count = max(
                            0,
                            min(
                                capacity,
                                round(
                                    capacity * factor * rng.uniform(
                                        0.55, 1.18
                                    )
                                )
                            )
                        )

                        timestamp = (
                            now - timedelta(days=day)
                        ).replace(
                            hour=hour,
                            minute=0,
                            second=0,
                            microsecond=0
                        ).isoformat(timespec="minutes")

                        con.execute("""
                            INSERT INTO occupancy_records(
                                room_id,
                                occupancy_count,
                                recorded_at,
                                source,
                                capacity_snapshot
                            )
                            VALUES(?,?,?,?,?)
                        """, (
                            room_id,
                            count,
                            timestamp,
                            "simulated_sensor",
                            capacity
                        ))


def room_rows():
    with connect() as con:
        rooms = [
            dict(row)
            for row in con.execute("""
                SELECT *
                FROM occupancy_rooms
                WHERE enabled=1
                ORDER BY floor, room_code
            """).fetchall()
        ]

        for room in rooms:
            latest = con.execute("""
                SELECT occupancy_count, recorded_at, capacity_snapshot
                FROM occupancy_records
                WHERE room_id=?
                ORDER BY recorded_at DESC, id DESC
                LIMIT 1
            """, (room["id"],)).fetchone()

            room["occupancy"] = (
                latest["occupancy_count"] if latest else 0
            )

            room["recorded_at"] = (
                latest["recorded_at"] if latest else None
            )

            if latest and latest["capacity_snapshot"]:
                room["capacity"] = latest["capacity_snapshot"]

            room["utilization_pct"] = (
                round(100 * room["occupancy"] / room["capacity"], 1)
                if room["capacity"] else 0
            )

            room["available_spaces"] = max(
                0, room["capacity"] - room["occupancy"]
            )

            room["status"] = (
                "Overcrowded"
                if room["utilization_pct"] > 100
                else "High"
                if room["utilization_pct"] >= 85
                else "Moderate"
                if room["utilization_pct"] >= 50
                else "Low"
            )

        return rooms


class SimulateInput(BaseModel):
    room_id: int | None = None
    occupancy_count: int | None = Field(
        default=None, ge=0, le=1000
    )


class AllocationInput(BaseModel):
    request_name: str = Field(min_length=2, max_length=100)
    people_count: int = Field(gt=0, le=500)


class AccessEventInput(BaseModel):
    badge_ref: str = Field(min_length=2, max_length=40)
    person_label: str = Field(min_length=2, max_length=80)
    room_id: int
    event_type: str = Field(pattern=r"^(Entry|Exit)$")
    decision: str = Field(pattern=r"^(Granted|Denied)$")
    reason: str = Field(default="", max_length=200)


def normalize_header(value):
    return (
        str(value or "")
        .strip()
        .lower()
        .replace("_", " ")
        .replace("-", " ")
        .replace("/", " ")
        .replace("  ", " ")
    )


def parse_timestamp(value):
    value = str(value or "").strip()

    if not value:
        raise ValueError("Date/time is required.")

    formats = [
        None,
        "%d-%m-%Y %H:%M",
        "%d/%m/%Y %H:%M",
        "%Y/%m/%d %H:%M",
        "%d-%m-%Y",
        "%d/%m/%Y",
        "%Y/%m/%d",
        "%Y-%m-%d"
    ]

    for fmt in formats:
        try:
            parsed = (
                datetime.fromisoformat(value.replace("Z", "+00:00"))
                if fmt is None
                else datetime.strptime(value, fmt)
            )
            return parsed.isoformat(timespec="seconds")
        except ValueError:
            continue

    raise ValueError(
        f"Invalid date/time '{value}'. Use YYYY-MM-DD HH:MM."
    )


def find_column(headers, aliases):
    for alias in aliases:
        if alias in headers:
            return headers[alias]
    return None


@router.post("/upload-csv")
async def upload_occupancy_csv(file: UploadFile = File(...)):
    """Validate and persist room occupancy readings from a CSV file."""

    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=400,
            detail="Please upload a .csv file."
        )

    raw = await file.read()

    if not raw:
        raise HTTPException(
            status_code=400,
            detail="The uploaded CSV file is empty."
        )

    if len(raw) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="CSV file must be smaller than 10 MB."
        )

    try:
        content = raw.decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(content))

        if not reader.fieldnames:
            raise HTTPException(
                status_code=400,
                detail="CSV file must contain a header row."
            )

        headers = {
            normalize_header(name): name
            for name in reader.fieldnames
            if name
        }

        timestamp_col = find_column(
            headers,
            ["date time", "datetime", "timestamp", "recorded at", "date"]
        )

        room_col = find_column(
            headers,
            ["room zone", "room", "room name", "room code", "zone"]
        )

        occupancy_col = find_column(
            headers,
            ["occupancy count", "occupancy", "people count", "people"]
        )

        capacity_col = find_column(
            headers,
            ["room capacity", "capacity"]
        )

        missing = []

        if not timestamp_col:
            missing.append("Date/time")

        if not room_col:
            missing.append("Room/zone")

        if not occupancy_col:
            missing.append("Occupancy count")

        if not capacity_col:
            missing.append("Room capacity")

        if missing:
            raise HTTPException(
                status_code=400,
                detail="Missing required CSV columns: "
                + ", ".join(missing)
            )

        # Match CSV room names/codes to existing configured rooms.
        with connect() as con:
            configured_rooms = con.execute("""
                SELECT id, room_code, room_name, capacity
                FROM occupancy_rooms
                WHERE enabled=1
            """).fetchall()

        room_lookup = {}

        for room in configured_rooms:
            room_lookup[room["room_code"].strip().casefold()] = dict(room)
            room_lookup[room["room_name"].strip().casefold()] = dict(room)

        parsed_rows = []
        errors = []

        for line_number, row in enumerate(reader, start=2):
            try:
                room_value = str(
                    row.get(room_col) or ""
                ).strip()

                room = room_lookup.get(room_value.casefold())

                if not room:
                    raise ValueError(
                        f"Unknown room '{room_value}'. Use a configured "
                        "room name or room code."
                    )

                timestamp = parse_timestamp(row.get(timestamp_col))

                occupancy = int(
                    str(row.get(occupancy_col) or "").strip()
                )

                capacity = int(
                    str(row.get(capacity_col) or "").strip()
                )

                if occupancy < 0:
                    raise ValueError("Occupancy cannot be negative.")

                if occupancy > 10000:
                    raise ValueError("Occupancy is too large.")

                if capacity <= 0:
                    raise ValueError("Room capacity must be greater than zero.")

                parsed_rows.append({
                    "room_id": room["id"],
                    "room_name": room["room_name"],
                    "room_code": room["room_code"],
                    "recorded_at": timestamp,
                    "occupancy_count": occupancy,
                    "capacity": capacity
                })

            except (ValueError, TypeError) as exc:
                errors.append(f"Row {line_number}: {exc}")

        if errors:
            raise HTTPException(
                status_code=400,
                detail={
                    "message": "CSV validation failed. No rows were imported.",
                    "errors": errors[:20],
                    "total_errors": len(errors)
                }
            )

        if not parsed_rows:
            raise HTTPException(
                status_code=400,
                detail="No valid data rows found in the CSV."
            )

        imported = 0
        overcrowded = 0

        # Insert all rows in one transaction.
        with connect() as con:
            for item in parsed_rows:
                con.execute("""
                    INSERT INTO occupancy_records(
                        room_id,
                        occupancy_count,
                        recorded_at,
                        source,
                        capacity_snapshot
                    )
                    VALUES(?,?,?,?,?)
                """, (
                    item["room_id"],
                    item["occupancy_count"],
                    item["recorded_at"],
                    "csv_import",
                    item["capacity"]
                ))

                imported += 1

                if item["occupancy_count"] > item["capacity"]:
                    overcrowded += 1

                    severity = (
                        "High"
                        if item["occupancy_count"] > item["capacity"] * 1.2
                        else "Medium"
                    )

                    con.execute("""
                        INSERT INTO occupancy_alerts(
                            room_id, severity, message, created_at
                        )
                        VALUES(?,?,?,?)
                    """, (
                        item["room_id"],
                        severity,
                        (
                            f"{item['room_name']} is over capacity "
                            f"({item['occupancy_count']}/{item['capacity']}) "
                            "according to an imported CSV reading."
                        ),
                        item["recorded_at"]
                    ))

        return {
            "message": "Occupancy CSV imported successfully.",
            "filename": file.filename,
            "imported_rows": imported,
            "overcrowded_readings": overcrowded,
            "source": "csv_import",
            "analysis": {
                "unique_rooms": len({
                    item["room_id"] for item in parsed_rows
                }),
                "average_occupancy": round(
                    mean([
                        item["occupancy_count"]
                        for item in parsed_rows
                    ]),
                    2
                ),
                "total_occupancy_readings": imported
            }
        }

    except HTTPException:
        raise

    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="CSV must use UTF-8 encoding."
        )

    except csv.Error as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Could not read CSV file: {exc}"
        )

    finally:
        await file.close()


@router.get("/overview")
def overview():
    rooms = room_rows()
    total = sum(r["occupancy"] for r in rooms)
    capacity = sum(r["capacity"] for r in rooms)

    with connect() as con:
        alerts_count = con.execute("""
            SELECT COUNT(*)
            FROM occupancy_alerts
            WHERE status='Open'
        """).fetchone()[0]

        allocations_count = con.execute("""
            SELECT COUNT(*)
            FROM workspace_allocations
            WHERE status='Allocated'
        """).fetchone()[0]

    return {
        "building_occupancy": total,
        "total_capacity": capacity,
        "utilization_pct": round(
            total / capacity * 100, 1
        ) if capacity else 0,
        "rooms_monitored": len(rooms),
        "overcrowded_rooms": sum(
            r["status"] == "Overcrowded" for r in rooms
        ),
        "open_alerts": alerts_count,
        "active_allocations": allocations_count
    }


@router.get("/rooms")
def rooms():
    return room_rows()


@router.get("/analytics")
def analytics():
    room_data = room_rows()
    by_floor = {}

    for room in room_data:
        item = by_floor.setdefault(
            room["floor"],
            {
                "floor": room["floor"],
                "occupancy": 0,
                "capacity": 0,
                "rooms": 0
            }
        )

        item["occupancy"] += room["occupancy"]
        item["capacity"] += room["capacity"]
        item["rooms"] += 1

    for item in by_floor.values():
        item["utilization_pct"] = (
            round(item["occupancy"] / item["capacity"] * 100, 1)
            if item["capacity"] else 0
        )

    return {
        "floors": list(by_floor.values()),
        "rooms": room_data,
        "peak_room": max(
            room_data,
            key=lambda x: x["utilization_pct"]
        ) if room_data else None,
        "underutilized_rooms": [
            room for room in room_data
            if room["utilization_pct"] < 30
        ]
    }


@router.post("/simulate")
def simulate(payload: SimulateInput):
    import random

    all_rooms = room_rows()

    if payload.room_id is not None:
        target = next(
            (r for r in all_rooms if r["id"] == payload.room_id),
            None
        )

        if not target:
            raise HTTPException(404, "Room not found")

        chosen = [target]
    else:
        chosen = all_rooms

    saved = []

    with connect() as con:
        for room in chosen:
            count = (
                payload.occupancy_count
                if payload.occupancy_count is not None
                else random.randint(
                    0,
                    room["capacity"] + max(
                        2, int(room["capacity"] * 0.15)
                    )
                )
            )

            timestamp = datetime.now().isoformat(timespec="seconds")

            con.execute("""
                INSERT INTO occupancy_records(
                    room_id, occupancy_count, recorded_at, source
                )
                VALUES(?,?,?,?)
            """, (
                room["id"],
                count,
                timestamp,
                "simulated_sensor"
            ))

            if count > room["capacity"]:
                severity = (
                    "High"
                    if count > room["capacity"] * 1.2
                    else "Medium"
                )

                con.execute("""
                    INSERT INTO occupancy_alerts(
                        room_id, severity, message, created_at
                    )
                    VALUES(?,?,?,?)
                """, (
                    room["id"],
                    severity,
                    (
                        f"{room['room_name']} is over capacity "
                        f"({count}/{room['capacity']})."
                    ),
                    timestamp
                ))

            saved.append({
                "room_id": room["id"],
                "room_name": room["room_name"],
                "occupancy": count,
                "capacity": room["capacity"],
                "recorded_at": timestamp
            })

    return {
        "message": f"{len(saved)} simulated occupancy reading(s) saved",
        "records": saved,
        "source": "simulated_sensor"
    }


@router.get("/history")
def history(room_id: int | None = None, limit: int = 200):
    limit = max(1, min(limit, 1000))

    with connect() as con:
        query = """
            SELECT
                o.*,
                r.room_name,
                r.room_code,
                r.floor,
                COALESCE(o.capacity_snapshot, r.capacity) AS capacity
            FROM occupancy_records o
            JOIN occupancy_rooms r ON r.id=o.room_id
        """

        args = []

        if room_id is not None:
            query += " WHERE o.room_id=?"
            args.append(room_id)

        query += " ORDER BY o.recorded_at DESC,o.id DESC LIMIT ?"
        args.append(limit)

        return [
            dict(row)
            for row in con.execute(query, args).fetchall()
        ]


@router.get("/heatmap")
def heatmap():
    return [
        {
            "room_id": room["id"],
            "room_code": room["room_code"],
            "room_name": room["room_name"],
            "floor": room["floor"],
            "occupancy": room["occupancy"],
            "capacity": room["capacity"],
            "utilization_pct": room["utilization_pct"],
            "level": (
                "high"
                if room["utilization_pct"] >= 85
                else "medium"
                if room["utilization_pct"] >= 50
                else "low"
            )
        }
        for room in room_rows()
    ]


@router.get("/forecast")
def forecast():
    with connect() as con:
        data = con.execute("""
            SELECT day, AVG(building_count) AS avg_count
            FROM (
                SELECT
                    substr(recorded_at,1,10) AS day,
                    recorded_at,
                    SUM(occupancy_count) AS building_count
                FROM occupancy_records
                GROUP BY substr(recorded_at,1,10), recorded_at
            )
            GROUP BY day
            ORDER BY day DESC
            LIMIT 7
        """).fetchall()

    values = [
        row["avg_count"] for row in reversed(data)
    ]

    baseline = mean(values) if values else 0

    trend = (
        (values[-1] - values[0]) / max(1, len(values) - 1)
        if len(values) > 1 else 0
    )

    return [
        {
            "day": (
                datetime.now().date() + timedelta(days=i + 1)
            ).isoformat(),
            "predicted_occupancy": max(
                0, round(baseline + trend * (i + 1))
            ),
            "model": "7-day moving-average trend"
        }
        for i in range(7)
    ]


@router.get("/alerts")
def alerts(status: str | None = None):
    with connect() as con:
        query = """
            SELECT a.*,r.room_name,r.room_code,r.floor
            FROM occupancy_alerts a
            JOIN occupancy_rooms r ON r.id=a.room_id
        """

        args = []

        if status:
            query += " WHERE a.status=?"
            args.append(status)

        query += " ORDER BY a.created_at DESC LIMIT 200"

        return [
            dict(row)
            for row in con.execute(query, args).fetchall()
        ]


@router.patch("/alerts/{alert_id}")
def update_alert(alert_id: int, status: str):
    if status not in ("Open", "Acknowledged", "Resolved"):
        raise HTTPException(400, "Invalid alert status")

    with connect() as con:
        cursor = con.execute(
            "UPDATE occupancy_alerts SET status=? WHERE id=?",
            (status, alert_id)
        )

        if not cursor.rowcount:
            raise HTTPException(404, "Alert not found")

    return {"id": alert_id, "status": status}


@router.post("/allocations")
def allocate(payload: AllocationInput):
    all_rooms = room_rows()

    options = [
        room for room in all_rooms
        if room["available_spaces"] >= payload.people_count
    ]

    if not options:
        raise HTTPException(
            409,
            "No room currently has enough available capacity"
        )

    best = min(
        options,
        key=lambda room: (
            room["capacity"] - payload.people_count,
            room["utilization_pct"]
        )
    )

    with connect() as con:
        cursor = con.execute("""
            INSERT INTO workspace_allocations(
                request_name, people_count, room_id, created_at
            )
            VALUES(?,?,?,?)
        """, (
            payload.request_name,
            payload.people_count,
            best["id"],
            datetime.now().isoformat(timespec="seconds")
        ))

        allocation_id = cursor.lastrowid

    return {
        "id": allocation_id,
        "request_name": payload.request_name,
        "people_count": payload.people_count,
        "room": best["room_name"],
        "room_code": best["room_code"],
        "floor": best["floor"],
        "status": "Allocated",
        "note": (
            "Recommendation based on latest occupancy readings; "
            "confirm with facility staff."
        )
    }


@router.get("/allocations")
def allocations():
    with connect() as con:
        return [
            dict(row)
            for row in con.execute("""
                SELECT
                    a.*,
                    r.room_name,
                    r.room_code,
                    r.floor
                FROM workspace_allocations a
                JOIN occupancy_rooms r ON r.id=a.room_id
                ORDER BY a.created_at DESC
            """).fetchall()
        ]


@router.get("/access/events")
def access_events(limit: int = 100, decision: str | None = None):
    limit = max(1, min(limit, 500))

    with connect() as con:
        query = """
            SELECT e.*,r.room_name,r.room_code,r.floor
            FROM access_events e
            JOIN occupancy_rooms r ON r.id=e.room_id
        """

        args = []

        if decision:
            if decision not in ("Granted", "Denied"):
                raise HTTPException(
                    400, "Decision must be Granted or Denied"
                )

            query += " WHERE e.decision=?"
            args.append(decision)

        query += " ORDER BY e.occurred_at DESC,e.id DESC LIMIT ?"
        args.append(limit)

        events = [
            dict(row)
            for row in con.execute(query, args).fetchall()
        ]

        totals = con.execute("""
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN decision='Granted' THEN 1 ELSE 0 END) AS granted,
                SUM(CASE WHEN decision='Denied' THEN 1 ELSE 0 END) AS denied
            FROM access_events
        """).fetchone()

    return {
        "events": events,
        "summary": {
            "total": totals["total"] or 0,
            "granted": totals["granted"] or 0,
            "denied": totals["denied"] or 0
        }
    }


@router.post("/access/events")
def record_access_event(payload: AccessEventInput):
    with connect() as con:
        room = con.execute("""
            SELECT id,room_name,room_code,floor
            FROM occupancy_rooms
            WHERE id=? AND enabled=1
        """, (payload.room_id,)).fetchone()

        if not room:
            raise HTTPException(404, "Room not found")

        timestamp = datetime.now().isoformat(timespec="seconds")

        cursor = con.execute("""
            INSERT INTO access_events(
                badge_ref,
                person_label,
                room_id,
                event_type,
                decision,
                reason,
                occurred_at
            )
            VALUES(?,?,?,?,?,?,?)
        """, (
            payload.badge_ref,
            payload.person_label,
            payload.room_id,
            payload.event_type,
            payload.decision,
            payload.reason,
            timestamp
        ))

        if payload.decision == "Denied":
            con.execute("""
                INSERT INTO occupancy_alerts(
                    room_id, severity, message, created_at
                )
                VALUES(?,?,?,?)
            """, (
                payload.room_id,
                "High",
                (
                    f"Access denied for {payload.person_label} "
                    f"({payload.badge_ref}). {payload.reason}"
                ).strip(),
                timestamp
            ))

    return {
        "id": cursor.lastrowid,
        "message": "Access event recorded",
        "decision": payload.decision,
        "room": room["room_name"],
        "occurred_at": timestamp
    }


@router.get("/visitor-movements")
def visitor_movements(
    person_label: str | None = None,
    limit: int = 200
):
    limit = max(1, min(limit, 1000))

    with connect() as con:
        query = """
            SELECT
                e.id,
                e.badge_ref,
                e.person_label,
                e.event_type,
                e.decision,
                e.reason,
                e.occurred_at,
                r.room_code,
                r.room_name,
                r.floor
            FROM access_events e
            JOIN occupancy_rooms r ON r.id=e.room_id
            WHERE
                e.person_label LIKE '%visitor%' COLLATE NOCASE
                OR e.badge_ref LIKE 'VIS-%'
        """

        args = []

        if person_label:
            query += " AND e.person_label=?"
            args.append(person_label)

        query += " ORDER BY e.occurred_at DESC,e.id DESC LIMIT ?"
        args.append(limit)

        return [
            dict(row)
            for row in con.execute(query, args).fetchall()
        ]
