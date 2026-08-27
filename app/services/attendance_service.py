import os
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from typing import Optional

from pymongo.errors import DuplicateKeyError

from app.db import (
    attendance_collection,
    attendance_events_collection,
    employees_collection,
)
from app.notifications import notify_late


LATE_GRACE_MINUTES = int(
    os.environ.get("LATE_GRACE_MINUTES", "10")
)

DEFAULT_DUPLICATE_INTERVAL_SECONDS = int(
    os.environ.get("DUPLICATE_INTERVAL_SECONDS", "30")
)

# Zimbabwe timezone
ZIMBABWE_TZ = ZoneInfo("Africa/Harare")


class AttendanceDuplicateError(Exception):
    """Raised when a duplicate attendance transition is detected."""


class AttendanceConflictError(Exception):
    """Raised when an employee has already checked out for the day."""


# ============================================================
# TIMEZONE HELPERS
# ============================================================

def to_zimbabwe_time(dt: datetime) -> datetime:
    """
    Convert a datetime to Zimbabwe local time.

    Handles both timezone-aware and naive datetimes.

    Naive datetimes coming from MongoDB are assumed to be UTC.
    """
    if dt is None:
        return None

    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)

    return dt.astimezone(ZIMBABWE_TZ)


def to_utc(dt: datetime) -> datetime:
    """
    Convert a datetime to UTC for MongoDB storage.

    Naive datetimes are assumed to already represent
    Zimbabwe local time.
    """
    if dt is None:
        return None

    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=ZIMBABWE_TZ)

    return dt.astimezone(timezone.utc)


def serialize_zimbabwe_time(dt) -> Optional[str]:
    """
    Convert a datetime to an ISO-8601 string in Zimbabwe time.

    Example:
        2026-08-16T11:02:00+02:00
    """
    if dt is None:
        return None

    if not isinstance(dt, datetime):
        return str(dt)

    return to_zimbabwe_time(dt).isoformat()


# ============================================================
# MAIN ATTENDANCE FUNCTION
# ============================================================

async def record_attendance_event(
    employee_id: str,
    employee_name: Optional[str] = None,
    *,
    timestamp: Optional[datetime] = None,
    source: str = "manual",
    notes: str = "",
    action: Optional[str] = None,
    duplicate_interval_seconds: int = DEFAULT_DUPLICATE_INTERVAL_SECONDS,
    emit_late_notification: bool = True,
    write_event_log: bool = True,
):
    """
    Create or update the daily attendance document.

    Timezone rules:
    - Application business time = Africa/Harare
    - MongoDB storage time = UTC
    - API response time = Africa/Harare

    Attendance rules:
    - First recognition/check-in creates the attendance record.
    - Repeated live recognitions do NOT create a checkout.
    - Checkout only happens when action="check_out" is explicitly supplied.
    """

    # ---------------------------------------------------------
    # Validate employee ID
    # ---------------------------------------------------------

    if not employee_id or not str(employee_id).strip():
        raise ValueError("employee_id is required")

    employee_id = str(employee_id).strip()

    # ---------------------------------------------------------
    # Clean employee name
    # ---------------------------------------------------------

    employee_name = (
        employee_name or "Unknown"
    ).strip() or "Unknown"

    # ---------------------------------------------------------
    # Determine timestamp
    # ---------------------------------------------------------

    if timestamp is None:
        rec_ts = datetime.now(ZIMBABWE_TZ)
    else:
        rec_ts = to_zimbabwe_time(timestamp)

    # Zimbabwe-local date
    today = rec_ts.date().isoformat()

    # UTC version used for MongoDB
    rec_ts_utc = to_utc(rec_ts)

    # ---------------------------------------------------------
    # Collections
    # ---------------------------------------------------------

    att_col = attendance_collection()
    events_col = attendance_events_collection()

    # =========================================================
    # DETERMINE REQUESTED ACTION
    # =========================================================

    is_checkout_request = (
        action == "check_out"
        or source in {"logout", "check_out"}
    )

    is_checkin_request = (
        action == "check_in"
        or action is None
    )

    # Prevent unused-variable warnings / keep explicit behavior.
    _ = is_checkin_request
    _ = duplicate_interval_seconds

    # =========================================================
    # FIND TODAY'S ATTENDANCE RECORD
    # =========================================================

    existing = await att_col.find_one(
        {
            "employee_id": employee_id,
            "date": today,
        }
    )

    # =========================================================
    # EXISTING ATTENDANCE RECORD
    # =========================================================

    if existing:

        # -----------------------------------------------------
        # Already checked out
        # -----------------------------------------------------

        if existing.get("check_out") is not None:

            if is_checkout_request:
                raise AttendanceConflictError(
                    f"Attendance already checked out for {today}"
                )

            # Live camera recognition after checkout
            # should NOT create another attendance event.
            return {
                "action": "already_checked_out",
                "employee_id": employee_id,
                "employee_name": employee_name,
                "date": today,
                "timestamp": serialize_zimbabwe_time(
                    existing.get("check_out")
                ),
                "check_in": serialize_zimbabwe_time(
                    existing.get("check_in")
                ),
                "check_out": serialize_zimbabwe_time(
                    existing.get("check_out")
                ),
                "status": "checked_out",
            }

        # -----------------------------------------------------
        # Explicit checkout
        # -----------------------------------------------------

        if is_checkout_request:

            check_in_ts_raw = existing.get("check_in")

            if check_in_ts_raw is None:
                raise RuntimeError(
                    "Attendance record is missing a check-in timestamp"
                )

            # Convert MongoDB timestamp to Zimbabwe time
            check_in_ts = to_zimbabwe_time(
                check_in_ts_raw
            )

            # Prevent checkout before check-in
            if rec_ts < check_in_ts:
                raise ValueError(
                    "Checkout time cannot be before check-in time"
                )

            update_result = await att_col.update_one(
                {"_id": existing["_id"]},
                {
                    "$set": {
                        "employee_name": employee_name,

                        # Store UTC in MongoDB
                        "check_out": rec_ts_utc,

                        "status": "checked_out",
                    }
                },
            )

            if update_result.modified_count != 1:
                raise RuntimeError(
                    "Failed to update attendance record"
                )

            # -------------------------------------------------
            # Write checkout event
            # -------------------------------------------------

            if write_event_log:
                await events_col.insert_one(
                    {
                        "employee_id": employee_id,
                        "employee_name": employee_name,
                        "date": today,

                        # Store UTC
                        "timestamp": rec_ts_utc,

                        "action": "check_out",
                        "source": source,
                        "notes": notes,
                    }
                )

            # -------------------------------------------------
            # Return checkout in Zimbabwe time
            # -------------------------------------------------

            return {
                "action": "check_out",
                "employee_id": employee_id,
                "employee_name": employee_name,
                "date": today,
                "timestamp": serialize_zimbabwe_time(
                    rec_ts
                ),
                "check_in": serialize_zimbabwe_time(
                    check_in_ts
                ),
                "check_out": serialize_zimbabwe_time(
                    rec_ts
                ),
                "status": "checked_out",
            }

        # -----------------------------------------------------
        # Existing check-in + another live recognition
        # -----------------------------------------------------

        check_in_ts = existing.get("check_in")

        # Do NOT turn this into checkout.
        #
        # The camera can recognize the same employee
        # many times throughout the day.
        #
        # Simply return the existing attendance state.

        return {
            "action": "already_checked_in",
            "employee_id": employee_id,
            "employee_name": employee_name,
            "date": today,
            "timestamp": serialize_zimbabwe_time(
                check_in_ts
            ),
            "check_in": serialize_zimbabwe_time(
                check_in_ts
            ),
            "check_out": None,
            "status": "present",
        }

    # =========================================================
    # NO ATTENDANCE RECORD YET
    # =========================================================

    if is_checkout_request:
        raise ValueError(
            "Cannot check out without a prior check-in"
        )

    # =========================================================
    # CREATE NEW CHECK-IN
    # =========================================================

    new_doc = {
        "employee_id": employee_id,
        "employee_name": employee_name,
        "date": today,

        # IMPORTANT:
        # Store UTC in MongoDB.
        "check_in": rec_ts_utc,

        "check_out": None,
        "status": "present",
    }

    try:

        await att_col.insert_one(new_doc)

    except DuplicateKeyError:

        # Another request may have inserted the attendance
        # record at exactly the same time.

        existing_after_race = await att_col.find_one(
            {
                "employee_id": employee_id,
                "date": today,
            }
        )

        if existing_after_race:

            check_in_after_race = (
                existing_after_race.get("check_in")
            )

            check_out_after_race = (
                existing_after_race.get("check_out")
            )

            return {
                "action": "already_checked_in",
                "employee_id": employee_id,
                "employee_name": employee_name,
                "date": today,

                "timestamp": serialize_zimbabwe_time(
                    check_in_after_race
                ),

                "check_in": serialize_zimbabwe_time(
                    check_in_after_race
                ),

                "check_out": serialize_zimbabwe_time(
                    check_out_after_race
                ),

                "status": (
                    "checked_out"
                    if check_out_after_race
                    else "present"
                ),
            }

        raise

    # =========================================================
    # WRITE CHECK-IN EVENT
    # =========================================================

    if write_event_log:

        await events_col.insert_one(
            {
                "employee_id": employee_id,
                "employee_name": employee_name,
                "date": today,

                # Store UTC
                "timestamp": rec_ts_utc,

                "action": "check_in",
                "source": source,
                "notes": notes,
            }
        )

    # =========================================================
    # LATE NOTIFICATION
    # =========================================================

    if emit_late_notification:

        try:

            emp_col = employees_collection()

            emp = await emp_col.find_one(
                {
                    "employee_id": employee_id
                }
            )

            if emp and emp.get("shift_start"):

                try:

                    hh, mm = emp[
                        "shift_start"
                    ].split(":")

                    # IMPORTANT:
                    # Create shift datetime in Zimbabwe time.
                    shift_dt = datetime(
                        rec_ts.year,
                        rec_ts.month,
                        rec_ts.day,
                        int(hh),
                        int(mm),
                        tzinfo=ZIMBABWE_TZ,
                    )

                    minutes_late = (
                        rec_ts - shift_dt
                    ).total_seconds() / 60

                    if (
                        minutes_late
                        > LATE_GRACE_MINUTES
                    ):

                        notify_late(
                            emp,
                            rec_ts.isoformat(),
                            minutes_late,
                        )

                except Exception:
                    # Do not allow notification errors
                    # to break attendance recording.
                    pass

        except Exception:
            # Do not allow employee lookup/notification
            # errors to break attendance recording.
            pass

    # =========================================================
    # RETURN NEW CHECK-IN
    # =========================================================

    return {
        "action": "check_in",
        "employee_id": employee_id,
        "employee_name": employee_name,
        "date": today,

        # Zimbabwe local time for the frontend
        "timestamp": serialize_zimbabwe_time(
            rec_ts
        ),

        "check_in": serialize_zimbabwe_time(
            rec_ts
        ),

        "check_out": None,

        "status": "present",
    }