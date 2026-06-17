
import os
import logging
from fastapi import APIRouter, Body, HTTPException
from datetime import datetime
from app.db import attendance_collection, employees_collection
from app.notifications import notify_late
from app.models import AttendanceLogIn

# Config
LATE_GRACE_MINUTES = int(os.environ.get('LATE_GRACE_MINUTES', '10'))
# minimum seconds between duplicate toggles (to avoid double check-ins from repeated recognition)
DUPLICATE_INTERVAL_SECONDS = int(os.environ.get('DUPLICATE_INTERVAL_SECONDS', '30'))
logger = logging.getLogger(__name__)

# Router (must be first)
router = APIRouter(prefix="/attendance", tags=["attendance"])

# Login (check-in)
@router.post("/login")
async def login_attendance(
    employee_id: str = Body(...),
    employee_name: str = Body(None),
    notes: str = Body("")
):
    col = attendance_collection()
    rec_ts = datetime.utcnow()

    # Prevent duplicate check-in if last record is already a check-in
    last = await col.find_one({"employee_id": employee_id}, sort=[("timestamp", -1)])
    if last and last.get("status") == "check-in":
        raise HTTPException(status_code=400, detail=f"Employee {employee_id} already checked in at {getattr(last.get('timestamp'), 'isoformat', lambda: str(last.get('timestamp')))()}")

    rec = {
        "employee_id": employee_id,
        "employee_name": employee_name or "Unknown",
        "timestamp": rec_ts,
        "status": "check-in",
        "notes": notes
    }
    await col.insert_one(rec)
    return {
        "status": "ok",
        "message": "Login (check-in) recorded",
        "timestamp": rec_ts.isoformat()
    }

# Logout (check-out)
@router.post("/logout")
async def logout_attendance(
    employee_id: str = Body(...),
    employee_name: str = Body(None),
    notes: str = Body("")
):
    col = attendance_collection()
    rec_ts = datetime.utcnow()

    # Only allow check-out if last record was a check-in
    last = await col.find_one({"employee_id": employee_id}, sort=[("timestamp", -1)])
    if not last or last.get("status") != "check-in":
        raise HTTPException(status_code=400, detail=f"No active check-in found for employee {employee_id}")

    rec = {
        "employee_id": employee_id,
        "employee_name": employee_name or "Unknown",
        "timestamp": rec_ts,
        "status": "check-out",
        "notes": notes
    }
    await col.insert_one(rec)
    return {
        "status": "ok",
        "message": "Logout (check-out) recorded",
        "timestamp": rec_ts.isoformat()
    }

# Auto log (face recognition)
@router.post("/log")
async def log_attendance(record: AttendanceLogIn):
    col = attendance_collection()
    rec_ts = datetime.utcnow()
    # Determine whether this should be a check-in or check-out based on last status
    last = await col.find_one({"employee_id": record.employee_id}, sort=[("timestamp", -1)])
    if last:
        last_ts = last.get("timestamp")
    else:
        last_ts = None

    # Default to check-in unless last was check-in (then toggle to check-out)
    if last and last.get("status") == "check-in":
        # prevent rapid duplicates
        if last_ts and (rec_ts - last_ts).total_seconds() < DUPLICATE_INTERVAL_SECONDS:
            raise HTTPException(status_code=400, detail="Duplicate attendance event detected")
        status = "check-out"
    else:
        status = "check-in"

    rec = {
        "employee_id": record.employee_id,
        "employee_name": record.employee_name or "Unknown",
        "timestamp": rec_ts,
        "status": status,
        "confidence": 1.0,
        "notes": record.notes or ""
    }
    await col.insert_one(rec)
    # Check lateness
    emp_col = employees_collection()
    emp = await emp_col.find_one({"employee_id": rec["employee_id"]})
    if emp and emp.get("shift_start"):
        try:
            hh, mm = emp["shift_start"].split(":")
            shift_dt = datetime(rec_ts.year, rec_ts.month, rec_ts.day, int(hh), int(mm))
            minutes_late = (rec_ts - shift_dt).total_seconds() / 60
            if minutes_late > LATE_GRACE_MINUTES:
                notify_late(emp, rec_ts.isoformat(), minutes_late)
        except Exception as e:
            logger.exception("Late check failed: %s", e)
    return {
        "status": "ok",
        "message": "Attendance logged successfully",
        "timestamp": rec_ts.isoformat()
    }

# Recent records
@router.get("/recent")
async def recent(limit: int = 50):
    col = attendance_collection()
    cursor = col.find().sort("timestamp", -1).limit(limit)
    out = []
    async for d in cursor:
        d["_id"] = str(d["_id"])
        # normalize timestamp for API consumers
        ts = d.get("timestamp")
        if hasattr(ts, 'isoformat'):
            d["timestamp"] = ts.isoformat()
        else:
            d["timestamp"] = str(ts)
        out.append(d)
    return out
