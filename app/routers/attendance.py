
import os
import logging
from fastapi import APIRouter, Body, HTTPException, Query
from datetime import datetime
from app.db import attendance_collection
from app.models import AttendanceLogIn
from zoneinfo import ZoneInfo
from app.services.attendance_service import (
    AttendanceConflictError,
    AttendanceDuplicateError,
    record_attendance_event,
)

# Config
LATE_GRACE_MINUTES = int(os.environ.get('LATE_GRACE_MINUTES', '10'))
# minimum seconds between duplicate toggles (to avoid double check-ins from repeated recognition)
DUPLICATE_INTERVAL_SECONDS = int(os.environ.get('DUPLICATE_INTERVAL_SECONDS', '30'))
logger = logging.getLogger(__name__)

# Router (must be first)
router = APIRouter(prefix="/attendance", tags=["attendance"])

@router.get("/history")
async def get_attendance_history(employee_id: str | None = Query(default=None)):
    """Return attendance history for a given employee as a simple day-by-day list."""
    if not employee_id:
        return []

    col = attendance_collection()
    cursor = col.find({"employee_id": employee_id}).sort("date", -1)

    history_by_date = {}
    async for record in cursor:
        date_value = record.get("date")
        if not date_value:
            continue

        entry = history_by_date.setdefault(
            date_value,
            {
                "attendance_id": record.get("attendance_id") or str(record.get("_id")) or f"{employee_id}-{date_value}",
                "employee_id": employee_id,
                "date": date_value,
                "check_in": None,
                "check_out": None,
                "status": "absent",
            },
        )

        check_in_value = record.get("check_in")
        check_out_value = record.get("check_out")
        if check_in_value and hasattr(check_in_value, "isoformat"):
          check_in_value = check_in_value.astimezone(
            ZoneInfo("UTC")
        ).isoformat().replace("+00:00", "Z")

        if check_out_value and hasattr(check_out_value, "isoformat"):
          check_out_value = check_out_value.astimezone(
           ZoneInfo("UTC")
      ).isoformat().replace("+00:00", "Z")

        if check_in_value and not entry["check_in"]:
            entry["check_in"] = check_in_value
        if check_out_value and not entry["check_out"]:
            entry["check_out"] = check_out_value

        if entry["check_in"] and entry["check_out"]:
            entry["status"] = "checked_out"
        elif entry["check_in"]:
            entry["status"] = "present"
        elif entry["check_out"]:
            entry["status"] = "checked_out"

    history = list(history_by_date.values())
    history.sort(key=lambda item: item["date"], reverse=True)
    return history

# Login (check-in)
@router.post("/login")
async def login_attendance(
    employee_id: str = Body(...),
    employee_name: str = Body(None),
    notes: str = Body("")
):
    try:
        result = await record_attendance_event(employee_id, employee_name, notes=notes, source="login", action="check_in")
    except AttendanceDuplicateError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except AttendanceConflictError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return {
        "status": "ok",
        "message": "Login (check-in) recorded",
        "timestamp": result["timestamp"],
        "date": result["date"],
    }

# Logout (check-out)
@router.post("/logout")
async def logout_attendance(
    employee_id: str = Body(...),
    employee_name: str = Body(None),
    notes: str = Body("")
):
    try:
        result = await record_attendance_event(employee_id, employee_name, notes=notes, source="logout", action="check_out")
    except AttendanceDuplicateError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except AttendanceConflictError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return {
        "status": "ok",
        "message": "Logout (check-out) recorded",
        "timestamp": result["timestamp"],
        "date": result["date"],
    }

# Auto log (face recognition)
@router.post("/log")
async def log_attendance(record: AttendanceLogIn):
    try:
        result = await record_attendance_event(
            record.employee_id,
            record.employee_name,
            notes=record.notes or "",
            source="face",
        )
    except AttendanceDuplicateError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except AttendanceConflictError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return {
        "status": "ok",
        "message": "Attendance logged successfully",
        "date": result["date"],
        "timestamp": result["timestamp"],
    }

# Recent records
@router.get("/recent")
async def recent(limit: int = 50):
    col = attendance_collection()
    cursor = col.find().sort("date", -1).limit(limit)
    out = []
    async for d in cursor:
        d["_id"] = str(d["_id"])
        if d.get("check_in") and hasattr(d["check_in"], 'isoformat'):
            d["check_in"] = d["check_in"].isoformat()
        elif d.get("check_in"):
            d["check_in"] = str(d["check_in"])
        if d.get("check_out") and hasattr(d["check_out"], 'isoformat'):
            d["check_out"] = d["check_out"].isoformat()
        elif d.get("check_out"):
            d["check_out"] = str(d["check_out"])
        if not d.get("timestamp"):
            d["timestamp"] = d.get("check_in") or d.get("check_out")
        out.append(d)
    return out
