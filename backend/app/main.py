
import csv
import io
import os
import re
from datetime import datetime, timedelta
from contextlib import asynccontextmanager
from statistics import mean
from typing import Optional

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .db import connect, init_db
from .simulator import generate_reading, ZONES
from .security import router as security_router, init_security_db
from .cost import router as cost_router, init_cost_db
from .intelligence import router as intelligence_router
from .automation import router as automation_router, init_automation_db
from .occupancy import router as occupancy_router, init_occupancy_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    init_security_db()
    init_cost_db()
    init_automation_db()
    init_occupancy_db()
    yield


app = FastAPI(
    title="Agentic FacilityOps API",
    version="1.5.0",
    description="Facility operations APIs for energy, maintenance, occupancy and security workflows.",
    lifespan=lifespan,
)

app.include_router(security_router)
app.include_router(cost_router)
app.include_router(intelligence_router)
app.include_router(automation_router)
app.include_router(occupancy_router)

cors_origins = [
    origin.strip()
    for origin in os.getenv(
        "FACILITYOPS_CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


class ReadingInput(BaseModel):
    zone: Optional[str] = None


class ScheduleInput(BaseModel):
    start_time: str = Field(pattern=r"^\d{2}:\d{2}$")
    end_time: str = Field(pattern=r"^\d{2}:\d{2}$")
    enabled: bool = True
    occupancy_based: bool = True


def rows(query, params=()):
    with connect() as con:
        return [
            dict(r)
            for r in con.execute(query, params).fetchall()
        ]


def normalize_header(value):
    return re.sub(
        r"[^a-z0-9]",
        "",
        str(value or "").strip().lower()
    )


def get_csv_value(row, aliases, default=None):
    normalized = {
        normalize_header(key): value
        for key, value in row.items()
    }

    for alias in aliases:
        key = normalize_header(alias)
        if key in normalized:
            value = normalized[key]
            if value is not None and str(value).strip() != "":
                return str(value).strip()

    return default


def parse_csv_number(value, field_name, row_number, default=0):
    if value is None or str(value).strip() == "":
        return default

    try:
        number = float(str(value).replace(",", "").strip())
    except (TypeError, ValueError):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid {field_name} at CSV row {row_number}."
        )

    if number < 0:
        raise HTTPException(
            status_code=400,
            detail=f"{field_name} cannot be negative at CSV row {row_number}."
        )

    return number


def parse_csv_datetime(value, row_number):
    if not value:
        raise HTTPException(
            status_code=400,
            detail=f"Missing Date/time at CSV row {row_number}."
        )

    value = str(value).strip()

    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
        "%d-%m-%Y %H:%M:%S",
        "%d-%m-%Y %H:%M",
        "%d-%m-%Y",
        "%d/%m/%Y %H:%M:%S",
        "%d/%m/%Y %H:%M",
        "%d/%m/%Y",
        "%m/%d/%Y %H:%M",
        "%m/%d/%Y",
    ]

    for fmt in formats:
        try:
            return datetime.strptime(value, fmt).isoformat(
                timespec="seconds"
            )
        except ValueError:
            continue

    try:
        return datetime.fromisoformat(
            value.replace("Z", "+00:00")
        ).isoformat(timespec="seconds")
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Invalid Date/time format at CSV row {row_number}. "
                "Use YYYY-MM-DD HH:MM:SS or DD-MM-YYYY."
            )
        )


def compute_summary():
    data = rows(
        "SELECT * FROM readings ORDER BY recorded_at DESC LIMIT 500"
    )

    if not data:
        return {}

    latest = data[:4]
    today = datetime.now().date().isoformat()

    today_rows = [
        r for r in data
        if r["recorded_at"][:10] == today
    ]

    scope = today_rows or latest

    electricity = sum(r["electricity_kwh"] for r in scope)
    water = sum(r["water_l"] for r in scope)
    gas = sum(r["gas_m3"] for r in scope)

    all_elec = [r["electricity_kwh"] for r in data]
    avg = mean(all_elec)

    anomalies = [
        r for r in data
        if r["electricity_kwh"] > avg * 1.55
    ]

    efficiency = max(
        40,
        min(
            99,
            round(100 - (len(anomalies) / max(len(data), 1)) * 180)
        )
    )

    return {
        "electricity_kwh": round(electricity, 2),
        "water_l": round(water, 2),
        "gas_m3": round(gas, 2),
        "estimated_savings_inr": round(electricity * 0.08 * 12, 2),
        "efficiency_score": efficiency,
        "carbon_reduction_pct": 15,
        "active_zones": len(set(r["zone"] for r in data)),
        "anomaly_count": len(anomalies),
        "reading_count": len(data),
    }


@app.get("/")
def root():
    return {
        "service": "FacilityOps Energy Agent",
        "status": "running",
        "docs": "/docs"
    }


# ---------------- ENERGY AGENT ----------------

@app.get("/api/energy/overview")
def overview():
    return compute_summary()


@app.get("/api/energy/readings")
def get_readings(limit: int = 80, zone: Optional[str] = None):
    limit = max(1, min(limit, 500))

    if zone:
        return rows(
            """
            SELECT * FROM readings
            WHERE zone=?
            ORDER BY recorded_at DESC
            LIMIT ?
            """,
            (zone, limit)
        )

    return rows(
        """
        SELECT * FROM readings
        ORDER BY recorded_at DESC
        LIMIT ?
        """,
        (limit,)
    )


@app.post("/api/energy/upload-csv")
async def upload_energy_csv(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=400,
            detail="Please upload a .csv file."
        )

    content = await file.read()

    if not content:
        raise HTTPException(
            status_code=400,
            detail="The uploaded CSV file is empty."
        )

    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="CSV file is too large. Maximum size is 10 MB."
        )

    try:
        decoded = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="CSV must use UTF-8 encoding."
        )

    reader = csv.DictReader(io.StringIO(decoded))

    if not reader.fieldnames:
        raise HTTPException(
            status_code=400,
            detail="CSV header row is missing."
        )

    headers = {
        normalize_header(header)
        for header in reader.fieldnames
    }

    required_groups = {
        "Date/time": [
            "datetime", "date", "timestamp", "recordedat", "time"
        ],
        "Zone": [
            "zone", "room", "location", "area"
        ],
        "Electricity consumption": [
            "electricityconsumption",
            "electricitykwh",
            "electricity",
            "electricityusage",
            "kwh"
        ],
        "Water consumption": [
            "waterconsumption",
            "waterl",
            "water",
            "waterusage",
            "litres",
            "liters"
        ],
    }

    for field_name, aliases in required_groups.items():
        if not any(normalize_header(a) in headers for a in aliases):
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Missing required CSV column: {field_name}. "
                    "Please check your CSV headers."
                )
            )

    records = []
    errors = []

    for row_number, row in enumerate(reader, start=2):
        if not any(
            str(value or "").strip()
            for value in row.values()
        ):
            continue

        try:
            recorded_at = parse_csv_datetime(
                get_csv_value(
                    row,
                    ["Date/time", "datetime", "date", "timestamp",
                     "recorded_at", "time"]
                ),
                row_number
            )

            zone = get_csv_value(
                row,
                ["zone", "room", "location", "area"]
            )

            if not zone or len(zone) > 100:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid zone at CSV row {row_number}."
                )

            electricity = parse_csv_number(
                get_csv_value(
                    row,
                    [
                        "electricity consumption",
                        "electricity_kwh",
                        "electricity",
                        "electricity usage",
                        "kwh"
                    ]
                ),
                "electricity consumption",
                row_number
            )

            water = parse_csv_number(
                get_csv_value(
                    row,
                    [
                        "water consumption",
                        "water_l",
                        "water",
                        "water usage",
                        "litres",
                        "liters"
                    ]
                ),
                "water consumption",
                row_number
            )

            gas = parse_csv_number(
                get_csv_value(row, ["gas_m3", "gas"], "0"),
                "gas",
                row_number
            )

            temperature = parse_csv_number(
                get_csv_value(
                    row,
                    ["temperature_c", "temperature"],
                    "0"
                ),
                "temperature",
                row_number
            )

            occupancy = parse_csv_number(
                get_csv_value(
                    row,
                    ["occupancy", "occupancy_count", "people"],
                    "0"
                ),
                "occupancy",
                row_number
            )

            if not occupancy.is_integer():
                raise HTTPException(
                    status_code=400,
                    detail=f"Occupancy must be a whole number at CSV row {row_number}."
                )

            records.append((
                recorded_at,
                zone,
                electricity,
                water,
                gas,
                temperature,
                int(occupancy),
                "csv_import"
            ))

        except HTTPException as exc:
            errors.append(str(exc.detail))

        if len(errors) >= 10:
            break

    if errors:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "CSV validation failed. No records were imported.",
                "errors": errors
            }
        )

    if not records:
        raise HTTPException(
            status_code=400,
            detail="No valid data rows found in the CSV file."
        )

    with connect() as con:
        con.executemany(
            """
            INSERT INTO readings(
                recorded_at,
                zone,
                electricity_kwh,
                water_l,
                gas_m3,
                temperature_c,
                occupancy,
                source
            )
            VALUES(?,?,?,?,?,?,?,?)
            """,
            records
        )

    return {
        "message": "Energy CSV imported successfully.",
        "records_imported": len(records),
        "source": "csv_import"
    }


@app.post("/api/energy/simulate")
def simulate(payload: ReadingInput):
    if payload.zone and payload.zone not in ZONES:
        raise HTTPException(400, "Unknown zone")

    item = generate_reading(payload.zone)

    with connect() as con:
        con.execute(
            """
            INSERT INTO readings(
                recorded_at,
                zone,
                electricity_kwh,
                water_l,
                gas_m3,
                temperature_c,
                occupancy,
                source
            )
            VALUES(?,?,?,?,?,?,?,?)
            """,
            tuple(
                item[k]
                for k in [
                    "recorded_at",
                    "zone",
                    "electricity_kwh",
                    "water_l",
                    "gas_m3",
                    "temperature_c",
                    "occupancy"
                ]
            ) + ("simulated_sensor",)
        )

    item["status"] = "saved"
    return item


@app.get("/api/energy/anomalies")
def anomalies():
    data = rows(
        "SELECT * FROM readings ORDER BY recorded_at DESC LIMIT 500"
    )

    if not data:
        return []

    avg = mean(r["electricity_kwh"] for r in data)
    found = []

    for r in data:
        if r["electricity_kwh"] > avg * 1.55:
            found.append({
                **r,
                "severity": (
                    "High"
                    if r["electricity_kwh"] > avg * 1.9
                    else "Medium"
                ),
                "reason": (
                    "Electricity use is significantly above "
                    "the monitored baseline."
                )
            })

    return found[:30]


@app.get("/api/energy/hvac")
def hvac():
    data = rows("""
        SELECT
            zone,
            AVG(temperature_c) avg_temp,
            AVG(electricity_kwh) avg_kwh,
            AVG(occupancy) avg_occupancy
        FROM readings
        GROUP BY zone
    """)

    result = []

    for r in data:
        score = max(
            45,
            min(
                98,
                round(
                    100
                    - abs(r["avg_temp"] - 23.5) * 8
                    - max(0, r["avg_kwh"] - 100) * 0.08
                )
            )
        )

        result.append({
            **r,
            "efficiency_score": score,
            "status": (
                "Optimal"
                if score >= 80
                else "Needs review"
                if score >= 65
                else "Inefficient"
            )
        })

    return result


@app.get("/api/energy/lighting")
def lighting():
    return rows(
        "SELECT * FROM lighting_schedules ORDER BY zone"
    )


@app.put("/api/energy/lighting/{schedule_id}")
def update_lighting(schedule_id: int, payload: ScheduleInput):
    with connect() as con:
        cur = con.execute(
            """
            UPDATE lighting_schedules
            SET start_time=?, end_time=?, enabled=?, occupancy_based=?
            WHERE id=?
            """,
            (
                payload.start_time,
                payload.end_time,
                int(payload.enabled),
                int(payload.occupancy_based),
                schedule_id
            )
        )

        if cur.rowcount == 0:
            raise HTTPException(404, "Schedule not found")

    return {
        "message": "Lighting schedule updated",
        "schedule_id": schedule_id
    }


@app.post("/api/energy/lighting/optimize")
def optimize_lighting():
    with connect() as con:
        con.execute("""
            UPDATE lighting_schedules
            SET occupancy_based=1
            WHERE zone!='Server Room'
        """)

        con.execute("""
            UPDATE lighting_schedules
            SET start_time='08:00', end_time='19:00'
            WHERE zone='Office Floors'
        """)

        con.execute("""
            UPDATE lighting_schedules
            SET start_time='08:30', end_time='18:30'
            WHERE zone='Meeting Rooms'
        """)

        con.execute("""
            UPDATE lighting_schedules
            SET start_time='07:00', end_time='20:00'
            WHERE zone='Common Areas'
        """)

    return {
        "message": "Recommended occupancy-aware lighting schedules applied."
    }


@app.get("/api/energy/recommendations")
def recommendations():
    summary = compute_summary()
    hvac_data = hvac()

    recs = [
        {
            "id": "EN-001",
            "priority": "High",
            "title": "Enable occupancy-based lighting",
            "detail": "Switch off or dim lights in unoccupied rooms outside scheduled hours.",
            "impact": "Estimated 8–12% lighting energy reduction",
            "category": "Lighting"
        },
        {
            "id": "EN-002",
            "priority": "High",
            "title": "Review HVAC setpoints",
            "detail": "Keep occupied-zone cooling near the facility comfort setpoint and review unusually low setpoints.",
            "impact": "Potential 5–10% HVAC energy reduction",
            "category": "HVAC"
        },
        {
            "id": "EN-003",
            "priority": "Medium",
            "title": "Investigate abnormal electricity loads",
            "detail": (
                f"{summary.get('anomaly_count', 0)} high-load readings "
                "were detected in the monitored sample."
            ),
            "impact": "Avoid unnecessary after-hours consumption",
            "category": "Anomaly"
        },
        {
            "id": "EN-004",
            "priority": "Medium",
            "title": "Track water consumption by zone",
            "detail": "Compare water use with occupancy and inspect unexplained overnight demand.",
            "impact": "Earlier leak and wastage identification",
            "category": "Water"
        }
    ]

    if any(x["efficiency_score"] < 70 for x in hvac_data):
        recs.insert(0, {
            "id": "EN-005",
            "priority": "High",
            "title": "Inspect HVAC performance",
            "detail": "At least one zone has a low HVAC efficiency score; inspect filters, schedules and temperature sensors.",
            "impact": "Improve comfort and reduce HVAC load",
            "category": "HVAC"
        })

    return recs


@app.get("/api/energy/forecast")
def forecast():
    data = rows("""
        SELECT recorded_at, electricity_kwh
        FROM readings
        ORDER BY recorded_at
    """)

    if not data:
        return []

    daily = {}

    for r in data:
        daily.setdefault(
            r["recorded_at"][:10], []
        ).append(r["electricity_kwh"])

    vals = [
        mean(v)
        for _, v in sorted(daily.items())
    ][-7:]

    baseline = mean(vals) if vals else 0

    trend = (
        (vals[-1] - vals[0]) / max(len(vals) - 1, 1)
        if len(vals) > 1
        else 0
    )

    return [
        {
            "date": (
                datetime.now().date()
                + timedelta(days=i)
            ).isoformat(),
            "predicted_kwh": round(
                max(0, baseline + trend * (i + 1)), 2
            ),
            "lower": round(
                max(0, (baseline + trend * (i + 1)) * 0.9), 2
            ),
            "upper": round(
                max(0, (baseline + trend * (i + 1)) * 1.1), 2
            )
        }
        for i in range(7)
    ]


# ---------------- MAINTENANCE AGENT ----------------

class WorkOrderInput(BaseModel):
    asset_id: int
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(
        default="Preventive maintenance task.",
        max_length=1000
    )
    priority: str = "Medium"
    assigned_to: str = "Unassigned"
    due_date: str


class TelemetryInput(BaseModel):
    asset_id: int


@app.get("/api/maintenance/overview")
def maintenance_overview():
    assets = maintenance_assets()
    orders = rows("SELECT * FROM work_orders")

    critical = sum(
        1 for a in assets
        if a["health_score"] < 60
    )

    open_orders = sum(
        1 for w in orders
        if w["status"] in ("Open", "In Progress")
    )

    return {
        "assets_monitored": len(assets),
        "average_health": (
            round(mean([a["health_score"] for a in assets]))
            if assets else 0
        ),
        "critical_assets": critical,
        "open_work_orders": open_orders,
        "predicted_maintenance": sum(
            1 for a in assets
            if a["maintenance_due_days"] <= 14
        )
    }


def maintenance_assets():
    assets = rows("SELECT * FROM assets ORDER BY id")
    output = []

    for a in assets:
        telemetry = rows(
            """
            SELECT * FROM asset_telemetry
            WHERE asset_id=?
            ORDER BY recorded_at DESC
            LIMIT 10
            """,
            (a["id"],)
        )

        if telemetry:
            t = telemetry[0]

            penalty = (
                max(0, t["temperature_c"] - 65) * 1.2
                + max(0, t["vibration_mm_s"] - 4) * 8
                + max(0, t["load_pct"] - 90) * 0.5
            )

            score = max(5, min(100, round(100 - penalty)))

        else:
            t = {
                "temperature_c": 0,
                "vibration_mm_s": 0,
                "load_pct": 0,
                "recorded_at": None
            }
            score = 100

        due = (
            max(1, round((score - 35) / 4))
            if score > 35 else 1
        )

        state = (
            "Critical"
            if score < 55
            else "Warning"
            if score < 75
            else "Healthy"
        )

        output.append({
            **a,
            "health_score": score,
            "health_status": state,
            "maintenance_due_days": due,
            "latest_telemetry": t
        })

    return output


@app.get("/api/maintenance/assets")
def get_maintenance_assets():
    return maintenance_assets()


@app.get("/api/maintenance/telemetry")
def maintenance_telemetry(
    asset_id: Optional[int] = None,
    limit: int = 100
):
    limit = max(1, min(limit, 500))

    if asset_id:
        return rows(
            """
            SELECT t.*, a.name asset_name, a.asset_code
            FROM asset_telemetry t
            JOIN assets a ON a.id=t.asset_id
            WHERE asset_id=?
            ORDER BY recorded_at DESC
            LIMIT ?
            """,
            (asset_id, limit)
        )

    return rows(
        """
        SELECT t.*, a.name asset_name, a.asset_code
        FROM asset_telemetry t
        JOIN assets a ON a.id=t.asset_id
        ORDER BY recorded_at DESC
        LIMIT ?
        """,
        (limit,)
    )


@app.post("/api/maintenance/simulate")
def simulate_asset_telemetry(payload: TelemetryInput):
    import random

    asset = rows(
        "SELECT * FROM assets WHERE id=?",
        (payload.asset_id,)
    )

    if not asset:
        raise HTTPException(404, "Asset not found")

    a = asset[0]

    temp = round(
        random.uniform(48, 70)
        + (15 if random.random() < 0.18 else 0),
        1
    )

    vibration = round(
        random.uniform(1.0, 4.5)
        + (3.5 if random.random() < 0.15 else 0),
        2
    )

    load = round(random.uniform(45, 92), 1)
    runtime = round(random.uniform(4, 12), 1)

    stamp = datetime.now().isoformat(timespec="minutes")

    with connect() as con:
        con.execute(
            """
            INSERT INTO asset_telemetry(
                asset_id,
                recorded_at,
                temperature_c,
                vibration_mm_s,
                load_pct,
                runtime_hours
            )
            VALUES(?,?,?,?,?,?)
            """,
            (
                payload.asset_id,
                stamp,
                temp,
                vibration,
                load,
                runtime
            )
        )

        con.execute(
            """
            UPDATE assets
            SET operating_hours=operating_hours+?
            WHERE id=?
            """,
            (runtime, payload.asset_id)
        )

    return {
        "asset_id": payload.asset_id,
        "asset_name": a["name"],
        "recorded_at": stamp,
        "temperature_c": temp,
        "vibration_mm_s": vibration,
        "load_pct": load,
        "runtime_hours": runtime
    }


@app.get("/api/maintenance/alerts")
def maintenance_alerts():
    alerts = []

    for a in maintenance_assets():
        t = a["latest_telemetry"]
        reasons = []

        if t["temperature_c"] > 65:
            reasons.append("High operating temperature")

        if t["vibration_mm_s"] > 4:
            reasons.append("Abnormal vibration")

        if t["load_pct"] > 90:
            reasons.append("High equipment load")

        if a["health_score"] < 75 or reasons:
            alerts.append({
                "asset_id": a["id"],
                "asset_name": a["name"],
                "asset_code": a["asset_code"],
                "severity": (
                    "Critical"
                    if a["health_score"] < 55
                    else "Warning"
                ),
                "health_score": a["health_score"],
                "reasons": (
                    reasons
                    or ["Equipment health score below target"]
                ),
                "recorded_at": t["recorded_at"]
            })

    return alerts


@app.get("/api/maintenance/schedule")
def maintenance_schedule():
    result = []

    for a in maintenance_assets():
        if a["maintenance_due_days"] <= 30:
            result.append({
                "asset_id": a["id"],
                "asset_name": a["name"],
                "asset_code": a["asset_code"],
                "health_score": a["health_score"],
                "due_in_days": a["maintenance_due_days"],
                "recommended_date": (
                    datetime.now().date()
                    + timedelta(days=a["maintenance_due_days"])
                ).isoformat(),
                "priority": (
                    "High"
                    if a["health_score"] < 65
                    else "Medium"
                )
            })

    return result


@app.get("/api/maintenance/work-orders")
def get_work_orders():
    return rows("""
        SELECT w.*, a.name asset_name, a.asset_code
        FROM work_orders w
        JOIN assets a ON a.id=w.asset_id
        ORDER BY w.id DESC
    """)


@app.post("/api/maintenance/work-orders")
def create_work_order(payload: WorkOrderInput):
    if payload.priority not in (
        "Low", "Medium", "High", "Critical"
    ):
        raise HTTPException(
            400,
            "Priority must be Low, Medium, High or Critical"
        )

    if not rows(
        "SELECT id FROM assets WHERE id=?",
        (payload.asset_id,)
    ):
        raise HTTPException(404, "Asset not found")

    with connect() as con:
        next_id = (
            con.execute(
                "SELECT COUNT(*) FROM work_orders"
            ).fetchone()[0] + 1001
        )

        code = f"WO-{next_id}"

        con.execute(
            """
            INSERT INTO work_orders(
                order_code,
                asset_id,
                title,
                description,
                priority,
                status,
                assigned_to,
                due_date,
                created_at
            )
            VALUES(?,?,?,?,?,?,?,?,?)
            """,
            (
                code,
                payload.asset_id,
                payload.title,
                payload.description,
                payload.priority,
                "Open",
                payload.assigned_to,
                payload.due_date,
                datetime.now().isoformat(timespec="minutes")
            )
        )

    return {
        "message": "Work order created",
        "order_code": code
    }


@app.patch("/api/maintenance/work-orders/{work_order_id}")
def update_work_order(work_order_id: int, status: str):
    if status not in (
        "Open", "In Progress", "Completed", "Cancelled"
    ):
        raise HTTPException(
            400,
            "Invalid work order status"
        )

    with connect() as con:
        cur = con.execute(
            "UPDATE work_orders SET status=? WHERE id=?",
            (status, work_order_id)
        )

        if cur.rowcount == 0:
            raise HTTPException(404, "Work order not found")

    return {
        "message": "Work order status updated",
        "status": status
    }
