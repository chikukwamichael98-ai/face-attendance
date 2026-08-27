from fastapi import APIRouter, HTTPException, Query
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from typing import Dict, Any, List, Optional

from app.db import (
    attendance_collection,
    employees_collection,
)
from app.services.attendance_service import record_attendance_event


router = APIRouter(
    prefix="/attendance-history",
    tags=["attendance-history"],
)

# ============================================================
# TIMEZONE
# ============================================================

ZIMBABWE_TZ = ZoneInfo("Africa/Harare")


# ============================================================
# TIMEZONE HELPERS
# ============================================================

def to_zimbabwe_time(dt: Optional[datetime]) -> Optional[datetime]:
    """
    Convert a datetime to Zimbabwe local time.

    MongoDB normally returns BSON datetimes as UTC/naive UTC,
    depending on the Mongo client configuration.
    """
    if dt is None:
        return None

    if not isinstance(dt, datetime):
        return None

    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)

    return dt.astimezone(ZIMBABWE_TZ)


def to_utc(dt: Optional[datetime]) -> Optional[datetime]:
    """
    Convert datetime to UTC for MongoDB-compatible comparisons.
    """
    if dt is None:
        return None

    if not isinstance(dt, datetime):
        return None

    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=ZIMBABWE_TZ)

    return dt.astimezone(timezone.utc)


def serialize_zimbabwe_time(
    dt: Optional[datetime],
) -> Optional[str]:
    """
    Convert datetime to ISO format using Zimbabwe timezone.

    Example:
        2026-08-16T11:02:00+02:00
    """
    if dt is None:
        return None

    if not isinstance(dt, datetime):
        return str(dt)

    return to_zimbabwe_time(dt).isoformat()


def parse_date_only(date_string: str):
    """
    Parse YYYY-MM-DD into a Python date.
    """
    try:
        return datetime.strptime(
            date_string,
            "%Y-%m-%d",
        ).date()
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid date format. Use YYYY-MM-DD",
        )


def parse_timestamp(timestamp_string: str) -> datetime:
    """
    Parse an ISO timestamp.

    If no timezone is supplied, treat it as Zimbabwe time.
    """
    try:
        value = timestamp_string.strip()

        # Support trailing Z
        value = value.replace("Z", "+00:00")

        dt = datetime.fromisoformat(value)

        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=ZIMBABWE_TZ)

        return dt.astimezone(ZIMBABWE_TZ)

    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=(
                "Invalid timestamp format. "
                "Use ISO format, e.g. "
                "2026-08-16T11:02:00+02:00"
            ),
        )


# ============================================================
# GET ATTENDANCE HISTORY
# ============================================================

@router.get("/")
async def get_attendance_history(
    employee_id: Optional[str] = Query(None),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=1000),
    skip: int = Query(0, ge=0),
) -> Dict[str, Any]:
    """
    Get filtered attendance history.

    Filters:
    - employee_id
    - start_date: YYYY-MM-DD
    - end_date: YYYY-MM-DD
    - status: present / checked_out
    """

    att_col = attendance_collection()

    filters: Dict[str, Any] = {}

    # --------------------------------------------------------
    # Employee filter
    # --------------------------------------------------------

    if employee_id:
        filters["employee_id"] = employee_id.strip()

    # --------------------------------------------------------
    # Status filter
    # --------------------------------------------------------

    if status:
        if status not in [
            "present",
            "checked_out",
        ]:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Invalid status. "
                    "Use 'present' or 'checked_out'."
                ),
            )

        filters["status"] = status

    # --------------------------------------------------------
    # Date filter
    #
    # Attendance documents use:
    #
    # "date": "2026-08-16"
    #
    # This is a Zimbabwe-local attendance date.
    # --------------------------------------------------------

    if start_date:
        parse_date_only(start_date)

    if end_date:
        parse_date_only(end_date)

    if start_date and end_date:

        if start_date > end_date:
            raise HTTPException(
                status_code=400,
                detail="start_date cannot be after end_date",
            )

        if start_date == end_date:
            filters["date"] = start_date
        else:
            filters["date"] = {
                "$gte": start_date,
                "$lte": end_date,
            }

    elif start_date:

        filters["date"] = {
            "$gte": start_date,
        }

    elif end_date:

        filters["date"] = {
            "$lte": end_date,
        }

    # --------------------------------------------------------
    # Total
    # --------------------------------------------------------

    total = await att_col.count_documents(filters)

    # --------------------------------------------------------
    # Records
    # --------------------------------------------------------

    cursor = (
        att_col.find(filters)
        .sort(
            [
                ("date", -1),
                ("check_in", -1),
            ]
        )
        .skip(skip)
        .limit(limit)
    )

    records: List[Dict[str, Any]] = []

    async for record in cursor:

        record["_id"] = str(record["_id"])

        # Convert timestamps to Zimbabwe time
        record["check_in"] = serialize_zimbabwe_time(
            record.get("check_in")
        )

        record["check_out"] = serialize_zimbabwe_time(
            record.get("check_out")
        )

        # Make sure department exists
        if "department" not in record:
            record["department"] = "Unknown"

        records.append(record)

    return {
        "status": "success",
        "data": {
            "total": total,
            "skip": skip,
            "limit": limit,
            "records": records,
        },
    }


# ============================================================
# DAILY SUMMARY
# ============================================================

@router.get("/daily-summary/{date}")
async def get_daily_summary(
    date: str,
) -> Dict[str, Any]:
    """
    Get complete attendance for a specific day.

    IMPORTANT:
    Every employee is returned.

    If the employee has no attendance record:
        status = "absent"
        check_in = None
        check_out = None
        hours_worked = "--"

    If the employee has checked in:
        status = "present"

    If checked out:
        status = "checked_out"
    """

    att_col = attendance_collection()
    emp_col = employees_collection()

    # --------------------------------------------------------
    # Validate date
    # --------------------------------------------------------

    target_date = parse_date_only(date)

    day_date = target_date.isoformat()

    # --------------------------------------------------------
    # Get all employees
    # --------------------------------------------------------

    all_employees = await emp_col.find(
        {},
        {
            "_id": 1,
            "employee_id": 1,
            "name": 1,
            "employee_name": 1,
            "role": 1,
            "department": 1,
            "shift_start": 1,
        },
    ).to_list(None)

    # --------------------------------------------------------
    # Create attendance map for EVERY employee
    #
    # This is the important change.
    #
    # Employees without attendance records are automatically
    # marked absent.
    # --------------------------------------------------------

    employee_attendance: Dict[str, Dict[str, Any]] = {}

    for employee in all_employees:

        emp_id = employee.get("employee_id")

        if not emp_id:
            continue

        employee_name = (
            employee.get("name")
            or employee.get("employee_name")
            or "Unknown"
        )

        department = (
            employee.get("department")
            or "Unknown"
        )

        employee_attendance[emp_id] = {
            "employee_id": emp_id,
            "employee_name": employee_name,
            "name": employee_name,
            "department": department,
            "role": employee.get("role"),
            "date": day_date,
            "check_in": None,
            "check_out": None,
            "hours_worked": "--",
            "duration_hours": None,
            "status": "absent",
        }

    # --------------------------------------------------------
    # Get attendance records for the selected day
    # --------------------------------------------------------

    day_records_cursor = (
        att_col.find(
            {
                "date": day_date,
            }
        )
        .sort("check_in", 1)
    )

    # --------------------------------------------------------
    # Apply actual attendance records
    # --------------------------------------------------------

    async for record in day_records_cursor:

        emp_id = record.get("employee_id")

        if not emp_id:
            continue

        # In case attendance exists for an employee that
        # has somehow been removed from employees collection,
        # still include them.
        if emp_id not in employee_attendance:

            employee_attendance[emp_id] = {
                "employee_id": emp_id,
                "employee_name": (
                    record.get("employee_name")
                    or "Unknown"
                ),
                "name": (
                    record.get("employee_name")
                    or "Unknown"
                ),
                "department": (
                    record.get("department")
                    or "Unknown"
                ),
                "role": None,
                "date": day_date,
                "check_in": None,
                "check_out": None,
                "hours_worked": "--",
                "duration_hours": None,
                "status": "absent",
            }

        attendance = employee_attendance[emp_id]

        # ----------------------------------------------------
        # Department
        # ----------------------------------------------------

        if record.get("department"):
            attendance["department"] = record[
                "department"
            ]

        # ----------------------------------------------------
        # Employee name
        # ----------------------------------------------------

        if record.get("employee_name"):
            attendance["employee_name"] = record[
                "employee_name"
            ]

            attendance["name"] = record[
                "employee_name"
            ]

        # ----------------------------------------------------
        # Check-in
        # ----------------------------------------------------

        check_in_raw = record.get("check_in")

        if check_in_raw:

            check_in_dt = to_zimbabwe_time(
                check_in_raw
            )

            attendance["check_in"] = (
                check_in_dt.isoformat()
            )

            attendance["_check_in_dt"] = check_in_dt

        # ----------------------------------------------------
        # Check-out
        # ----------------------------------------------------

        check_out_raw = record.get("check_out")

        if check_out_raw:

            check_out_dt = to_zimbabwe_time(
                check_out_raw
            )

            attendance["check_out"] = (
                check_out_dt.isoformat()
            )

            attendance["_check_out_dt"] = check_out_dt

        # ----------------------------------------------------
        # Status
        # ----------------------------------------------------

        if check_in_raw:

            if check_out_raw:
                attendance["status"] = "checked_out"
            else:
                attendance["status"] = "present"

    # --------------------------------------------------------
    # Calculate hours worked
    # --------------------------------------------------------

    now_zimbabwe = datetime.now(
        ZIMBABWE_TZ
    )

    for attendance in employee_attendance.values():

        check_in_dt = attendance.pop(
            "_check_in_dt",
            None,
        )

        check_out_dt = attendance.pop(
            "_check_out_dt",
            None,
        )

        if not check_in_dt:
            attendance["hours_worked"] = "--"
            attendance["duration_hours"] = None
            continue

        # If employee has checked out, use checkout time.
        #
        # Otherwise calculate live hours up to now.
        end_dt = (
            check_out_dt
            if check_out_dt
            else now_zimbabwe
        )

        duration = end_dt - check_in_dt

        total_seconds = max(
            0,
            int(
                duration.total_seconds()
            ),
        )

        hours = total_seconds // 3600

        minutes = (
            total_seconds % 3600
        ) // 60

        attendance["hours_worked"] = (
            f"{hours}h {minutes}m"
        )

        attendance["duration_hours"] = round(
            total_seconds / 3600,
            2,
        )

    # --------------------------------------------------------
    # Convert map to list
    # --------------------------------------------------------

    attendance_list = list(
        employee_attendance.values()
    )

    # --------------------------------------------------------
    # Sort by employee name
    # --------------------------------------------------------

    attendance_list.sort(
        key=lambda employee: (
            employee.get("employee_name")
            or ""
        ).lower()
    )

    # --------------------------------------------------------
    # Counts
    # --------------------------------------------------------

    total_employees = len(all_employees)

    present = len(
        [
            employee
            for employee in attendance_list
            if employee["status"]
            in [
                "present",
                "checked_out",
            ]
        ]
    )

    absent = total_employees - present

    # --------------------------------------------------------
    # Late arrivals
    # --------------------------------------------------------

    late_arrivals: List[
        Dict[str, Any]
    ] = []

    for attendance in attendance_list:

        check_in_string = attendance.get(
            "check_in"
        )

        if not check_in_string:
            continue

        emp_id = attendance.get(
            "employee_id"
        )

        employee = next(
            (
                employee
                for employee in all_employees
                if employee.get("employee_id")
                == emp_id
            ),
            None,
        )

        if not employee:
            continue

        shift_start = employee.get(
            "shift_start"
        )

        if not shift_start:
            continue

        try:

            hh, mm = shift_start.split(":")

            shift_dt = datetime(
                target_date.year,
                target_date.month,
                target_date.day,
                int(hh),
                int(mm),
                tzinfo=ZIMBABWE_TZ,
            )

            check_in_dt = datetime.fromisoformat(
                check_in_string
            )

            if check_in_dt.tzinfo is None:
                check_in_dt = check_in_dt.replace(
                    tzinfo=ZIMBABWE_TZ
                )

            check_in_dt = check_in_dt.astimezone(
                ZIMBABWE_TZ
            )

            if check_in_dt > shift_dt:

                minutes_late = int(
                    (
                        check_in_dt
                        - shift_dt
                    ).total_seconds()
                    / 60
                )

                late_arrivals.append(
                    {
                        "employee_id": emp_id,
                        "employee_name": attendance.get(
                            "employee_name"
                        ),
                        "department": attendance.get(
                            "department"
                        ),
                        "shift_start": shift_start,
                        "actual_checkin": attendance.get(
                            "check_in"
                        ),
                        "minutes_late": minutes_late,
                    }
                )

        except (
            ValueError,
            TypeError,
        ):
            continue

    # --------------------------------------------------------
    # Response
    # --------------------------------------------------------

    return {
        "status": "success",
        "data": {
            "date": day_date,

            "summary": {
                "total_employees": total_employees,
                "present": present,
                "absent": absent,
                "attendance_percentage": round(
                    (
                        present
                        / total_employees
                        * 100
                    )
                    if total_employees > 0
                    else 0,
                    2,
                ),
                "late_arrivals": len(
                    late_arrivals
                ),
            },

            "attendance": attendance_list,

            "late_arrivals": late_arrivals,
        },
    }


# ============================================================
# EMPLOYEE ATTENDANCE HISTORY
# ============================================================

@router.get("/employee/{employee_id}")
async def get_employee_attendance_history(
    employee_id: str,
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    limit: int = Query(
        100,
        ge=1,
        le=500,
    ),
    skip: int = Query(
        0,
        ge=0,
    ),
) -> Dict[str, Any]:

    att_col = attendance_collection()
    emp_col = employees_collection()

    # --------------------------------------------------------
    # Verify employee
    # --------------------------------------------------------

    employee = await emp_col.find_one(
        {
            "employee_id": employee_id
        }
    )

    if not employee:
        raise HTTPException(
            status_code=404,
            detail="Employee not found",
        )

    # --------------------------------------------------------
    # Build filters
    #
    # Attendance uses local date strings, so use "date"
    # rather than querying the UTC check_in datetime.
    # --------------------------------------------------------

    filters = {
        "employee_id": employee_id
    }

    if start_date:
        parse_date_only(start_date)

    if end_date:
        parse_date_only(end_date)

    if start_date and end_date:

        if start_date > end_date:
            raise HTTPException(
                status_code=400,
                detail=(
                    "start_date cannot be after "
                    "end_date"
                ),
            )

        if start_date == end_date:
            filters["date"] = start_date
        else:
            filters["date"] = {
                "$gte": start_date,
                "$lte": end_date,
            }

    elif start_date:

        filters["date"] = {
            "$gte": start_date,
        }

    elif end_date:

        filters["date"] = {
            "$lte": end_date,
        }

    # --------------------------------------------------------
    # Total
    # --------------------------------------------------------

    total = await att_col.count_documents(
        filters
    )

    # --------------------------------------------------------
    # Records
    # --------------------------------------------------------

    cursor = (
        att_col.find(filters)
        .sort("date", -1)
        .skip(skip)
        .limit(limit)
    )

    records = []

    async for record in cursor:

        record["_id"] = str(
            record["_id"]
        )

        record["check_in"] = (
            serialize_zimbabwe_time(
                record.get("check_in")
            )
        )

        record["check_out"] = (
            serialize_zimbabwe_time(
                record.get("check_out")
            )
        )

        # Ensure department is available.
        record["department"] = (
            record.get("department")
            or employee.get("department")
            or "Unknown"
        )

        # Ensure employee name is available.
        record["employee_name"] = (
            record.get("employee_name")
            or employee.get("name")
            or "Unknown"
        )

        records.append(record)

    # --------------------------------------------------------
    # Statistics
    # --------------------------------------------------------

    total_days = 0
    present_days = 0

    if start_date and end_date:

        start = parse_date_only(
            start_date
        )

        end = parse_date_only(
            end_date
        )

        total_days = (
            end - start
        ).days + 1

        # Find unique attendance dates
        # for this employee.
        days_with_checkin = await att_col.distinct(
            "date",
            {
                "employee_id": employee_id,
                "date": {
                    "$gte": start_date,
                    "$lte": end_date,
                },
            },
        )

        present_days = len(
            days_with_checkin
        )

    elif start_date:

        # If only start_date is supplied,
        # calculate from start date to today.

        start = parse_date_only(
            start_date
        )

        today = datetime.now(
            ZIMBABWE_TZ
        ).date()

        if start <= today:

            total_days = (
                today - start
            ).days + 1

            days_with_checkin = (
                await att_col.distinct(
                    "date",
                    {
                        "employee_id": employee_id,
                        "date": {
                            "$gte": start_date,
                            "$lte": today.isoformat(),
                        },
                    },
                )
            )

            present_days = len(
                days_with_checkin
            )

    elif end_date:

        end = parse_date_only(
            end_date
        )

        today = datetime.now(
            ZIMBABWE_TZ
        ).date()

        if end >= today:

            total_days = (
                end - today
            ).days + 1

            days_with_checkin = (
                await att_col.distinct(
                    "date",
                    {
                        "employee_id": employee_id,
                        "date": {
                            "$gte": today.isoformat(),
                            "$lte": end_date,
                        },
                    },
                )
            )

            present_days = len(
                days_with_checkin
            )

    return {
        "status": "success",

        "data": {

            "employee": {
                "employee_id": employee.get(
                    "employee_id"
                ),

                "name": employee.get(
                    "name"
                ),

                "role": employee.get(
                    "role"
                ),

                "department": employee.get(
                    "department"
                ),
            },

            "statistics": {

                "total_records": total,

                "total_days_in_period": total_days,

                "days_present": present_days,

                "days_absent": (
                    max(
                        0,
                        total_days
                        - present_days,
                    )
                    if total_days > 0
                    else 0
                ),

                "attendance_percentage": round(
                    (
                        present_days
                        / total_days
                        * 100
                    )
                    if total_days > 0
                    else 0,
                    2,
                ),
            },

            "records": records,

            "pagination": {
                "skip": skip,
                "limit": limit,
                "total": total,
            },
        },
    }


# ============================================================
# MANUAL ATTENDANCE ENTRY
# ============================================================

@router.post("/manual-entry")
async def add_manual_attendance_entry(
    employee_id: str = Query(...),
    timestamp_str: str = Query(...),
    status: str = Query(...),
    notes: Optional[str] = Query(None),
) -> Dict[str, Any]:

    # --------------------------------------------------------
    # Validate status
    # --------------------------------------------------------

    if status not in [
        "present",
        "checked_out",
    ]:
        raise HTTPException(
            status_code=400,
            detail=(
                "Status must be "
                "'present' or 'checked_out'"
            ),
        )

    emp_col = employees_collection()

    # --------------------------------------------------------
    # Verify employee
    # --------------------------------------------------------

    employee = await emp_col.find_one(
        {
            "employee_id": employee_id
        }
    )

    if not employee:
        raise HTTPException(
            status_code=404,
            detail="Employee not found",
        )

    # --------------------------------------------------------
    # Parse timestamp
    # --------------------------------------------------------

    timestamp = parse_timestamp(
        timestamp_str
    )

    # --------------------------------------------------------
    # Record attendance
    # --------------------------------------------------------

    result = await record_attendance_event(
        employee_id=employee_id,

        employee_name=(
            employee.get("name")
            or employee.get("employee_name")
            or "Unknown"
        ),

        timestamp=timestamp,

        source="manual",

        notes=notes or "Manual entry",

        action=(
            "check_in"
            if status == "present"
            else "check_out"
        ),

        write_event_log=False,
    )

    # --------------------------------------------------------
    # Response
    # --------------------------------------------------------

    return {
        "status": "success",

        "message": (
            "Attendance record added manually"
        ),

        "data": {

            "employee_id": employee_id,

            "employee_name": (
                employee.get("name")
                or employee.get(
                    "employee_name"
                )
                or "Unknown"
            ),

            "department": (
                employee.get("department")
                or "Unknown"
            ),

            "date": result.get(
                "date"
            ),

            "check_in": result.get(
                "check_in"
            ),

            "check_out": result.get(
                "check_out"
            ),

            "status": result.get(
                "status"
            ),

            "timestamp": result.get(
                "timestamp"
            ),
        },
    }