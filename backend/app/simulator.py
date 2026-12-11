from datetime import datetime
import random

ZONES = ["Office Floors", "Meeting Rooms", "Server Room", "Common Areas"]

def generate_reading(zone=None):
    zone = zone or random.choice(ZONES)
    base = {"Office Floors": 120, "Meeting Rooms": 40, "Server Room": 165, "Common Areas": 52}[zone]
    hour = datetime.now().hour
    occupied = random.randint(8, 45) if 8 <= hour <= 19 else random.randint(0, 7)
    # Occasionally simulate a high-load event so anomaly detection can be demonstrated.
    spike = random.choice([1, 1, 1, 1, 1.85])
    return {
        "recorded_at": datetime.now().isoformat(timespec="minutes"),
        "zone": zone,
        "electricity_kwh": round(base * (1.2 if 8 <= hour <= 19 else .65) * random.uniform(.9, 1.12) * spike, 2),
        "water_l": round(occupied * random.uniform(1.3, 2.0) + random.uniform(2, 8), 2),
        "gas_m3": round(random.uniform(.2, 2.1), 2),
        "temperature_c": round(random.uniform(21, 28), 1),
        "occupancy": occupied
    }
