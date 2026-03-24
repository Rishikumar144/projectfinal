"""
CSV Data Layer
Replaces SQLAlchemy/PostgreSQL with local CSV files.
Three CSVs: vehicles.csv, service_types.csv, service_records.csv
"""
import csv
import os
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any

# ── paths ────────────────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VEHICLES_CSV       = os.path.join(BASE_DIR, "vehicles.csv")
SERVICE_TYPES_CSV  = os.path.join(BASE_DIR, "service_types.csv")
SERVICE_RECORDS_CSV= os.path.join(BASE_DIR, "service_records.csv")

VEHICLES_FIELDS        = ["id", "vehicle_number", "owner_name", "model", "created_at"]
SERVICE_TYPES_FIELDS   = ["id", "name", "interval_days"]
SERVICE_RECORDS_FIELDS = ["id", "vehicle_id", "service_type_id",
                          "service_date", "next_service_date", "notes", "created_at"]

DT_FMT = "%Y-%m-%d %H:%M:%S"

# ── helpers ───────────────────────────────────────────────────────────────────
def _ensure(path: str, fields: List[str]):
    if not os.path.exists(path):
        with open(path, "w", newline="") as f:
            csv.DictWriter(f, fieldnames=fields).writeheader()

def _read(path: str, fields: List[str]) -> List[Dict]:
    _ensure(path, fields)
    with open(path, newline="") as f:
        return list(csv.DictReader(f))

def _write(path: str, fields: List[str], rows: List[Dict]):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

def _next_id(rows: List[Dict]) -> int:
    return max((int(r["id"]) for r in rows), default=0) + 1

def _dt(s: str) -> datetime:
    return datetime.strptime(s, DT_FMT)

def _fdt(d: datetime) -> str:
    return d.strftime(DT_FMT)

def _now() -> str:
    return _fdt(datetime.utcnow())

# ── Vehicle CRUD ──────────────────────────────────────────────────────────────
def get_vehicles(skip: int = 0, limit: int = 100) -> List[Dict]:
    rows = _read(VEHICLES_CSV, VEHICLES_FIELDS)
    return rows[skip: skip + limit]

def get_vehicle(vehicle_id: int) -> Optional[Dict]:
    for r in _read(VEHICLES_CSV, VEHICLES_FIELDS):
        if int(r["id"]) == vehicle_id:
            return r
    return None

def get_vehicle_by_number(vehicle_number: str) -> Optional[Dict]:
    for r in _read(VEHICLES_CSV, VEHICLES_FIELDS):
        if r["vehicle_number"].strip().lower() == vehicle_number.strip().lower():
            return r
    return None

def create_vehicle(vehicle_number: str, owner_name: str, model: str) -> Dict:
    rows = _read(VEHICLES_CSV, VEHICLES_FIELDS)
    new = {
        "id": _next_id(rows),
        "vehicle_number": vehicle_number,
        "owner_name": owner_name,
        "model": model,
        "created_at": _now(),
    }
    rows.append(new)
    _write(VEHICLES_CSV, VEHICLES_FIELDS, rows)
    return new

def delete_vehicle(vehicle_id: int) -> bool:
    rows = _read(VEHICLES_CSV, VEHICLES_FIELDS)
    new_rows = [r for r in rows if int(r["id"]) != vehicle_id]
    if len(new_rows) == len(rows):
        return False
    _write(VEHICLES_CSV, VEHICLES_FIELDS, new_rows)
    # cascade delete service records
    sr = _read(SERVICE_RECORDS_CSV, SERVICE_RECORDS_FIELDS)
    _write(SERVICE_RECORDS_CSV, SERVICE_RECORDS_FIELDS,
           [r for r in sr if int(r["vehicle_id"]) != vehicle_id])
    return True

# ── ServiceType CRUD ──────────────────────────────────────────────────────────
def get_service_types() -> List[Dict]:
    return _read(SERVICE_TYPES_CSV, SERVICE_TYPES_FIELDS)

def get_service_type(service_type_id: int) -> Optional[Dict]:
    for r in _read(SERVICE_TYPES_CSV, SERVICE_TYPES_FIELDS):
        if int(r["id"]) == service_type_id:
            return r
    return None

def create_service_type(name: str, interval_days: int) -> Dict:
    rows = _read(SERVICE_TYPES_CSV, SERVICE_TYPES_FIELDS)
    new = {"id": _next_id(rows), "name": name, "interval_days": interval_days}
    rows.append(new)
    _write(SERVICE_TYPES_CSV, SERVICE_TYPES_FIELDS, rows)
    return new

# ── ServiceRecord CRUD ────────────────────────────────────────────────────────
def create_service_record(vehicle_id: int, service_type_id: int,
                          service_date: datetime, notes: str = "") -> Dict:
    st = get_service_type(service_type_id)
    if not st:
        raise ValueError(f"Service type {service_type_id} not found")
    next_dt = service_date + timedelta(days=int(st["interval_days"]))
    rows = _read(SERVICE_RECORDS_CSV, SERVICE_RECORDS_FIELDS)
    new = {
        "id": _next_id(rows),
        "vehicle_id": vehicle_id,
        "service_type_id": service_type_id,
        "service_date": _fdt(service_date),
        "next_service_date": _fdt(next_dt),
        "notes": notes or "",
        "created_at": _now(),
    }
    rows.append(new)
    _write(SERVICE_RECORDS_CSV, SERVICE_RECORDS_FIELDS, rows)
    return new

def get_all_service_records(skip: int = 0, limit: int = 100) -> List[Dict]:
    rows = _read(SERVICE_RECORDS_CSV, SERVICE_RECORDS_FIELDS)
    rows.sort(key=lambda r: r["next_service_date"])
    return rows[skip: skip + limit]

def get_service_records_by_vehicle(vehicle_id: int) -> List[Dict]:
    rows = _read(SERVICE_RECORDS_CSV, SERVICE_RECORDS_FIELDS)
    filtered = [r for r in rows if int(r["vehicle_id"]) == vehicle_id]
    filtered.sort(key=lambda r: r["service_date"], reverse=True)
    return filtered

def get_overdue_services() -> List[Dict]:
    now = _fdt(datetime.utcnow())
    rows = _read(SERVICE_RECORDS_CSV, SERVICE_RECORDS_FIELDS)
    out = [r for r in rows if r["next_service_date"] < now]
    out.sort(key=lambda r: r["next_service_date"])
    return out

def get_upcoming_services(days_ahead: int = 30) -> List[Dict]:
    now = datetime.utcnow()
    future = now + timedelta(days=days_ahead)
    rows = _read(SERVICE_RECORDS_CSV, SERVICE_RECORDS_FIELDS)
    out = [r for r in rows
           if _dt(r["next_service_date"]) >= now and _dt(r["next_service_date"]) <= future]
    out.sort(key=lambda r: r["next_service_date"])
    return out

# ── Enrichment (mirrors service_logic.py) ────────────────────────────────────
def enrich_record(record: Dict) -> Dict:
    """Add vehicle info, service type name, status, days_until_due to a record dict."""
    vehicle  = get_vehicle(int(record["vehicle_id"]))
    stype    = get_service_type(int(record["service_type_id"]))
    now      = datetime.utcnow()
    next_dt  = _dt(record["next_service_date"])
    delta    = (next_dt - now).days

    if delta < 0:
        status = "OVERDUE"
    elif delta <= 7:
        status = "DUE"
    else:
        status = "UPCOMING"

    return {
        **record,
        "vehicle_number":  vehicle["vehicle_number"]  if vehicle else "Unknown",
        "owner_name":      vehicle["owner_name"]       if vehicle else "Unknown",
        "model":           vehicle["model"]             if vehicle else "Unknown",
        "service_type_name": stype["name"]             if stype   else "Unknown",
        "status":          status,
        "days_until_due":  delta,
    }

def get_enriched_all(skip=0, limit=100):
    return [enrich_record(r) for r in get_all_service_records(skip, limit)]

def get_enriched_overdue():
    return [enrich_record(r) for r in get_overdue_services()]

def get_enriched_upcoming(days_ahead=30):
    return [enrich_record(r) for r in get_upcoming_services(days_ahead)]

def get_vehicle_history(vehicle_id: int):
    vehicle = get_vehicle(vehicle_id)
    records = [enrich_record(r) for r in get_service_records_by_vehicle(vehicle_id)]
    return vehicle, records
