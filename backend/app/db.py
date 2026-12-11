
import os
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parents[1] / "energy_facility.db"
DB_PATH = Path(os.getenv("FACILITYOPS_DB_PATH", str(DEFAULT_DB_PATH))).expanduser()


def connect():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with connect() as con:
        # Energy readings
        con.executescript("""
        CREATE TABLE IF NOT EXISTS readings (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          recorded_at TEXT NOT NULL,
          zone TEXT NOT NULL,
          electricity_kwh REAL NOT NULL,
          water_l REAL NOT NULL,
          gas_m3 REAL NOT NULL,
          temperature_c REAL NOT NULL,
          occupancy INTEGER NOT NULL,
          source TEXT NOT NULL DEFAULT 'simulated_sensor'
        );
        """)

        # Migrate existing Energy databases without deleting records.
        reading_columns = {
            row[1]
            for row in con.execute("PRAGMA table_info(readings)").fetchall()
        }

        if "source" not in reading_columns:
            con.execute("""
                ALTER TABLE readings
                ADD COLUMN source TEXT NOT NULL DEFAULT 'simulated_sensor'
            """)

        con.executescript("""
        CREATE TABLE IF NOT EXISTS lighting_schedules (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          zone TEXT NOT NULL UNIQUE,
          start_time TEXT NOT NULL,
          end_time TEXT NOT NULL,
          enabled INTEGER NOT NULL DEFAULT 1,
          occupancy_based INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS assets (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          asset_code TEXT NOT NULL UNIQUE,
          name TEXT NOT NULL,
          category TEXT NOT NULL,
          location TEXT NOT NULL,
          installed_on TEXT NOT NULL,
          criticality TEXT NOT NULL,
          operating_hours REAL NOT NULL DEFAULT 0,
          status TEXT NOT NULL DEFAULT 'Operational'
        );

        CREATE TABLE IF NOT EXISTS asset_telemetry (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          asset_id INTEGER NOT NULL,
          recorded_at TEXT NOT NULL,
          temperature_c REAL NOT NULL,
          vibration_mm_s REAL NOT NULL,
          load_pct REAL NOT NULL,
          runtime_hours REAL NOT NULL,
          FOREIGN KEY(asset_id) REFERENCES assets(id)
        );

        CREATE TABLE IF NOT EXISTS work_orders (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          order_code TEXT NOT NULL UNIQUE,
          asset_id INTEGER NOT NULL,
          title TEXT NOT NULL,
          description TEXT NOT NULL,
          priority TEXT NOT NULL,
          status TEXT NOT NULL DEFAULT 'Open',
          assigned_to TEXT NOT NULL DEFAULT 'Unassigned',
          due_date TEXT NOT NULL,
          created_at TEXT NOT NULL,
          FOREIGN KEY(asset_id) REFERENCES assets(id)
        );
        """)

        # Seed Maintenance demo assets only when no assets exist.
        asset_count = con.execute(
            "SELECT COUNT(*) FROM assets"
        ).fetchone()[0]

        if asset_count == 0:
            from datetime import datetime, date, timedelta
            import random

            assets = [
                (
                    'AST-HVAC-001',
                    'Central HVAC Chiller',
                    'HVAC',
                    'Plant Room',
                    '2021-04-15',
                    'Critical',
                    12800,
                    'Operational'
                ),
                (
                    'AST-PUMP-002',
                    'Water Pump P-02',
                    'Pump',
                    'Basement',
                    '2022-08-10',
                    'High',
                    7600,
                    'Operational'
                ),
                (
                    'AST-GEN-003',
                    'Backup Generator',
                    'Generator',
                    'Utility Block',
                    '2020-02-20',
                    'Critical',
                    9400,
                    'Operational'
                ),
                (
                    'AST-LIFT-004',
                    'Passenger Lift A',
                    'Lift',
                    'Block A',
                    '2023-01-12',
                    'High',
                    5100,
                    'Operational'
                ),
                (
                    'AST-AHU-005',
                    'Air Handling Unit 05',
                    'HVAC',
                    'Floor 5',
                    '2022-11-05',
                    'Medium',
                    6200,
                    'Operational'
                ),
                (
                    'AST-COMP-006',
                    'Air Compressor',
                    'Compressor',
                    'Workshop',
                    '2019-06-01',
                    'Medium',
                    15400,
                    'Operational'
                )
            ]

            con.executemany("""
                INSERT INTO assets(
                    asset_code,
                    name,
                    category,
                    location,
                    installed_on,
                    criticality,
                    operating_hours,
                    status
                )
                VALUES(?,?,?,?,?,?,?,?)
            """, assets)

            random.seed(31)

            for asset_id in range(1, 7):
                for n in range(12):
                    temp = random.uniform(43, 68) + (
                        13 if asset_id == 1 and n == 11 else 0
                    )

                    vibration = random.uniform(1.0, 4.2) + (
                        4.2 if asset_id == 2 and n == 10 else 0
                    )

                    load = random.uniform(42, 88) + (
                        18 if asset_id == 6 and n == 9 else 0
                    )

                    con.execute("""
                        INSERT INTO asset_telemetry(
                            asset_id,
                            recorded_at,
                            temperature_c,
                            vibration_mm_s,
                            load_pct,
                            runtime_hours
                        )
                        VALUES(?,?,?,?,?,?)
                    """, (
                        asset_id,
                        (
                            datetime.now()
                            - timedelta(hours=12 * (11 - n))
                        ).isoformat(timespec='minutes'),
                        round(temp, 1),
                        round(vibration, 2),
                        round(min(load, 100), 1),
                        round(random.uniform(5, 12), 1)
                    ))

            con.execute("""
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
            """, (
                'WO-1001',
                1,
                'Inspect chiller temperature',
                'Check condenser performance and refrigerant pressure.',
                'High',
                'Open',
                'Maintenance Team A',
                (date.today() + timedelta(days=1)).isoformat(),
                datetime.now().isoformat(timespec='minutes')
            ))

        # Seed Energy demo readings only when the readings table is empty.
        reading_count = con.execute(
            "SELECT COUNT(*) FROM readings"
        ).fetchone()[0]

        if reading_count == 0:
            from datetime import datetime, timedelta
            import random

            random.seed(17)
            now = datetime.now()

            zones = [
                "Office Floors",
                "Meeting Rooms",
                "Server Room",
                "Common Areas"
            ]

            for day in range(13, -1, -1):
                for zone in zones:
                    base = {
                        "Office Floors": 118,
                        "Meeting Rooms": 38,
                        "Server Room": 165,
                        "Common Areas": 52
                    }[zone]

                    for slot in range(0, 24, 3):
                        dt = (
                            now - timedelta(days=day)
                        ).replace(
                            hour=slot,
                            minute=0,
                            second=0,
                            microsecond=0
                        )

                        occupied = (
                            random.randint(5, 48)
                            if 8 <= slot <= 18
                            else random.randint(0, 8)
                        )

                        factor = (
                            1.25 if 8 <= slot <= 18 else 0.65
                        )

                        electricity = (
                            base * factor * random.uniform(0.86, 1.14)
                        )

                        water = (
                            occupied * random.uniform(1.2, 2.1)
                            + random.uniform(2, 9)
                        )

                        gas = random.uniform(0.2, 1.8)
                        temperature = random.uniform(21, 27)

                        con.execute("""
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
                        """, (
                            dt.isoformat(timespec="minutes"),
                            zone,
                            round(electricity, 2),
                            round(water, 2),
                            round(gas, 2),
                            round(temperature, 1),
                            occupied,
                            "simulated_sensor"
                        ))

            schedules = [
                ("Office Floors", "08:00", "19:00", 1, 1),
                ("Meeting Rooms", "08:30", "18:30", 1, 1),
                ("Server Room", "00:00", "23:59", 1, 0),
                ("Common Areas", "07:00", "21:00", 1, 1)
            ]

            con.executemany("""
                INSERT OR IGNORE INTO lighting_schedules(
                    zone,
                    start_time,
                    end_time,
                    enabled,
                    occupancy_based
                )
                VALUES(?,?,?,?,?)
            """, schedules)
