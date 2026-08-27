from fastapi import APIRouter, HTTPException, Query
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import os
import calendar

from app.db import (
    employees_collection,
    attendance_collection,
    face_rejections_collection,
)


router = APIRouter(
    prefix="/dashboard",
    tags=["dashboard"],
)


# =========================================================
# HELPERS
# =========================================================

def get_configured_status(
    env_name: str,
    default: str = "Unavailable",
) -> str:
    """
    Get service status from an environment variable.

    Example:

        CAMERA_STATUS=Online
        SYSTEM_STATUS=Connected
        MODEL_STATUS=Ready
        RECOGNITION_STATUS=Ready
    """

    value = os.getenv(env_name, default)

    if not value:
        return default

    return value


def safe_float(value) -> Optional[float]:
    try:
        if value is None:
            return None

        return float(value)

    except (TypeError, ValueError):
        return None


def format_confidence(value):
    """
    Convert confidence values into a frontend-friendly percentage.
    """

    value = safe_float(value)

    if value is None:
        return None

    if value <= 1:
        value *= 100

    return round(value, 2)


def get_month_working_days(
    year: int,
    month: int,
) -> int:
    """
    Count Monday-Friday days in a month.
    """

    _, days_in_month = calendar.monthrange(
        year,
        month,
    )

    working_days = 0

    for day in range(1, days_in_month + 1):

        current = datetime(
            year,
            month,
            day,
        )

        if current.weekday() < 5:
            working_days += 1

    return working_days


# =========================================================
# EMPLOYEE COUNTS
# =========================================================

async def get_employee_statistics(
    emp_col,
):
    """
    Get employee totals.

    IMPORTANT:

    total_employees is the actual number of employees.

    active_employees is the number of employees who are
    active and NOT on leave.

    on_leave is calculated separately.

    Example:

        3 employees
        0 on leave

    gives:

        total_employees = 3
        active_employees = 3
        on_leave = 0
    """

    total_employees = await emp_col.count_documents({})

    # -----------------------------------------------------
    # ON LEAVE
    # -----------------------------------------------------

    on_leave = await emp_col.count_documents(
        {
            "leave_status": {
                "$nin": [
                    None,
                    "",
                    "none",
                    "None",
                    "NONE",
                    "not_on_leave",
                    "active",
                ]
            }
        }
    )

    # -----------------------------------------------------
    # ACTIVE EMPLOYEES
    # -----------------------------------------------------

    active_employees = max(
        total_employees - on_leave,
        0,
    )

    return {
        "total_employees": total_employees,
        "active_employees": active_employees,
        "on_leave": on_leave,
    }


# =========================================================
# GET PRESENT EMPLOYEE IDS
# =========================================================

async def get_present_employee_ids(
    attendance_col,
    date_string: str,
):
    """
    Return unique employee IDs who checked in on a
    particular date.

    This is extremely important.

    If Michael is recognized 100 times today, he is
    still only ONE present employee.
    """

    pipeline = [
        {
            "$match": {
                "date": date_string,
                "check_in": {
                    "$exists": True,
                    "$ne": None,
                },
                "employee_id": {
                    "$exists": True,
                    "$ne": None,
                },
            }
        },
        {
            "$group": {
                "_id": "$employee_id",
            }
        },
    ]

    result = await attendance_col.aggregate(
        pipeline
    ).to_list(None)

    return {
        item["_id"]
        for item in result
        if item.get("_id") is not None
    }


# =========================================================
# TODAY ATTENDANCE
# =========================================================

async def get_today_attendance(
    attendance_col,
    total_employees: int,
    on_leave: int,
):
    """
    Calculate today's attendance.

    Required result when:

        total_employees = 3
        present = 1
        on_leave = 0

    is:

        absent = 2
        attendance_percentage = 33.33
    """

    now = datetime.utcnow()

    today_string = now.date().isoformat()

    # -----------------------------------------------------
    # PRESENT
    # -----------------------------------------------------

    present_ids = await get_present_employee_ids(
        attendance_col,
        today_string,
    )

    present = len(present_ids)

    # Never allow present to exceed total employees.
    present = min(
        present,
        total_employees,
    )

    # -----------------------------------------------------
    # ABSENT
    # -----------------------------------------------------

    absent = max(
        0,
        total_employees
        - present
        - on_leave,
    )

    # -----------------------------------------------------
    # LATE
    # -----------------------------------------------------

    late_pipeline = [
        {
            "$match": {
                "date": today_string,
                "status": "late",
                "employee_id": {
                    "$exists": True,
                    "$ne": None,
                },
            }
        },
        {
            "$group": {
                "_id": "$employee_id",
            }
        },
        {
            "$count": "count",
        },
    ]

    late_result = await attendance_col.aggregate(
        late_pipeline
    ).to_list(1)

    late = (
        late_result[0]["count"]
        if late_result
        else 0
    )

    late = min(
        late,
        present,
    )

    # -----------------------------------------------------
    # ON TIME
    # -----------------------------------------------------

    on_time = max(
        0,
        present - late,
    )

    # -----------------------------------------------------
    # ATTENDANCE %
    # -----------------------------------------------------

    attendance_percentage = (
        (present / total_employees) * 100
        if total_employees > 0
        else 0
    )

    return {
        "date": today_string,
        "present": present,
        "absent": absent,
        "late": late,
        "on_time": on_time,
        "attendance_percentage": round(
            attendance_percentage,
            2,
        ),
    }


# =========================================================
# WEEKLY ATTENDANCE
# =========================================================

async def get_weekly_attendance(
    attendance_col,
    total_employees: int,
    on_leave: int = 0,
):
    """
    Return attendance data in the exact structure expected
    by WeeklyLineChart in Dashboard.jsx.
    """

    today = datetime.utcnow()

    start_date = datetime(
        today.year,
        today.month,
        today.day,
    ) - timedelta(
        days=today.weekday()
    )

    days = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
    ]

    weekly = []

    for i, day_name in enumerate(days):

        current_date = (
            start_date
            + timedelta(days=i)
        )

        # Do not calculate future dates.
        if current_date.date() > today.date():
            break

        date_string = (
            current_date.date().isoformat()
        )

        # -------------------------------------------------
        # PRESENT
        # -------------------------------------------------

        present_ids = (
            await get_present_employee_ids(
                attendance_col,
                date_string,
            )
        )

        present = len(present_ids)

        present = min(
            present,
            total_employees,
        )

        # -------------------------------------------------
        # ABSENT
        # -------------------------------------------------

        absent = max(
            0,
            total_employees
            - present
            - on_leave,
        )

        # -------------------------------------------------
        # LATE
        # -------------------------------------------------

        late_pipeline = [
            {
                "$match": {
                    "date": date_string,
                    "status": "late",
                    "employee_id": {
                        "$exists": True,
                        "$ne": None,
                    },
                }
            },
            {
                "$group": {
                    "_id": "$employee_id",
                }
            },
            {
                "$count": "count",
            },
        ]

        late_result = (
            await attendance_col.aggregate(
                late_pipeline
            ).to_list(1)
        )

        late = (
            late_result[0]["count"]
            if late_result
            else 0
        )

        late = min(
            late,
            present,
        )

        weekly.append(
            {
                "day": day_name,
                "present": present,
                "absent": absent,
                "late": late,
            }
        )

    return weekly


# =========================================================
# RECOGNITION ACCURACY
# =========================================================

async def get_recognition_accuracy(
    attendance_col,
) -> float:
    """
    Calculate average recognition confidence.

    Supports:

        0.95

    or:

        95
    """

    cursor = (
        attendance_col
        .find(
            {
                "confidence": {
                    "$exists": True,
                    "$ne": None,
                }
            },
            {
                "confidence": 1,
            },
        )
        .sort(
            "check_in",
            -1,
        )
        .limit(1000)
    )

    values = []

    async for record in cursor:

        confidence = safe_float(
            record.get("confidence")
        )

        if confidence is None:
            continue

        if confidence <= 1:
            confidence *= 100

        if 0 <= confidence <= 100:
            values.append(confidence)

    if not values:
        return 0.0

    return round(
        sum(values) / len(values),
        2,
    )


# =========================================================
# RECENT ACTIVITY
# =========================================================

async def get_recent_activity(
    attendance_col,
    limit: int = 10,
):
    """
    Format attendance records for Dashboard.jsx.
    """

    cursor = (
        attendance_col
        .find({})
        .sort(
            "check_in",
            -1,
        )
        .limit(limit)
    )

    rows = []

    async for record in cursor:

        check_in = record.get(
            "check_in"
        )

        check_out = record.get(
            "check_out"
        )

        timestamp_value = (
            check_in
            or check_out
        )

        if hasattr(
            timestamp_value,
            "isoformat",
        ):

            timestamp = (
                timestamp_value.isoformat()
            )

        elif timestamp_value is not None:

            timestamp = str(
                timestamp_value
            )

        else:

            timestamp = "-"

        employee_name = (
            record.get(
                "employee_name"
            )
            or record.get(
                "name"
            )
            or record.get(
                "employee"
            )
            or "Unknown"
        )

        confidence = format_confidence(
            record.get(
                "confidence"
            )
        )

        rows.append(
            {
                "employee_id": record.get(
                    "employee_id"
                ),

                "employee_name": employee_name,

                "name": employee_name,

                "employee": employee_name,

                "timestamp": timestamp,

                "time": timestamp,

                "status": (
                    record.get("status")
                    or "present"
                ),

                "confidence": confidence,
            }
        )

    return rows


# =========================================================
# ATTENDANCE LOGS
# =========================================================

async def get_latest_logs(
    attendance_col,
    limit: int = 10,
):
    """
    Format attendance records for
    AttendanceLogsTable in Dashboard.jsx.
    """

    cursor = (
        attendance_col
        .find({})
        .sort(
            "check_in",
            -1,
        )
        .limit(limit)
    )

    rows = []

    async for record in cursor:

        check_in = record.get(
            "check_in"
        )

        check_out = record.get(
            "check_out"
        )

        timestamp_value = (
            check_in
            or check_out
        )

        if hasattr(
            timestamp_value,
            "isoformat",
        ):

            timestamp = (
                timestamp_value.isoformat()
            )

        elif timestamp_value is not None:

            timestamp = str(
                timestamp_value
            )

        else:

            timestamp = "-"

        employee_id = record.get(
            "employee_id"
        )

        action = (
            record.get("action")
            or record.get("status")
            or (
                "check_in"
                if check_in
                else "attendance"
            )
        )

        device = (
            record.get("device")
            or record.get("camera")
            or record.get("device_name")
            or "Face Recognition"
        )

        rows.append(
            {
                "employee_id": employee_id,

                "id": employee_id,

                "timestamp": timestamp,

                "action": action,

                "device": device,
            }
        )

    return rows


# =========================================================
# DASHBOARD STATISTICS
# =========================================================

@router.get("/statistics")
async def get_dashboard_statistics() -> Dict[str, Any]:

    try:

        emp_col = employees_collection()

        att_col = attendance_collection()

        rejections_col = (
            face_rejections_collection()
        )

        # -------------------------------------------------
        # CURRENT TIME
        # -------------------------------------------------

        now = datetime.utcnow()

        today_start = datetime(
            now.year,
            now.month,
            now.day,
            0,
            0,
            0,
        )

        today_end = (
            today_start
            + timedelta(days=1)
            - timedelta(microseconds=1)
        )

        week_start = (
            today_start
            - timedelta(
                days=today_start.weekday()
            )
        )

        week_end = (
            week_start
            + timedelta(days=7)
            - timedelta(microseconds=1)
        )

        month_start = datetime(
            now.year,
            now.month,
            1,
        )

        if now.month == 12:

            next_month = datetime(
                now.year + 1,
                1,
                1,
            )

        else:

            next_month = datetime(
                now.year,
                now.month + 1,
                1,
            )

        month_end = (
            next_month
            - timedelta(
                microseconds=1
            )
        )

        # -------------------------------------------------
        # DATABASE HEALTH
        # -------------------------------------------------

        await emp_col.count_documents(
            {},
            limit=1,
        )

        system_status = (
            get_configured_status(
                "SYSTEM_STATUS",
                "Connected",
            )
        )

        # -------------------------------------------------
        # EMPLOYEE STATISTICS
        # -------------------------------------------------

        employee_stats = (
            await get_employee_statistics(
                emp_col
            )
        )

        total_employees = (
            employee_stats[
                "total_employees"
            ]
        )

        active_employees = (
            employee_stats[
                "active_employees"
            ]
        )

        on_leave = (
            employee_stats[
                "on_leave"
            ]
        )

        # -------------------------------------------------
        # TODAY
        # -------------------------------------------------

        today_data = (
            await get_today_attendance(
                att_col,
                total_employees,
                on_leave,
            )
        )

        present_today = (
            today_data["present"]
        )

        absent_today = (
            today_data["absent"]
        )

        late_today = (
            today_data["late"]
        )

        on_time_today = (
            today_data["on_time"]
        )

        attendance_percentage_today = (
            today_data[
                "attendance_percentage"
            ]
        )

        # -------------------------------------------------
        # WEEKLY
        # -------------------------------------------------

        weekly_days = (
            await get_weekly_attendance(
                att_col,
                total_employees,
                on_leave,
            )
        )

        weekly_present = sum(
            day["present"]
            for day in weekly_days
        )

        weekly_absent = sum(
            day["absent"]
            for day in weekly_days
        )

        # -------------------------------------------------
        # MONTHLY
        # -------------------------------------------------

        working_days = (
            get_month_working_days(
                now.year,
                now.month,
            )
        )

        # Calculate employee-days, not just unique
        # employees for the whole month.
        #
        # Example:
        #
        # 3 employees x 10 working days
        # = 30 expected employee-days

        monthly_present = 0
        monthly_absent = 0

        current_date = month_start

        while current_date <= now:

            # Only Monday-Friday.
            if current_date.weekday() < 5:

                date_string = (
                    current_date.date()
                    .isoformat()
                )

                present_ids = (
                    await get_present_employee_ids(
                        att_col,
                        date_string,
                    )
                )

                daily_present = min(
                    len(present_ids),
                    total_employees,
                )

                daily_absent = max(
                    0,
                    total_employees
                    - daily_present
                    - on_leave,
                )

                monthly_present += (
                    daily_present
                )

                monthly_absent += (
                    daily_absent
                )

            current_date += timedelta(
                days=1
            )

        monthly_expected = (
            monthly_present
            + monthly_absent
        )

        monthly_attendance_percentage = (
            (
                monthly_present
                / monthly_expected
            )
            * 100
            if monthly_expected > 0
            else 0
        )

        # -------------------------------------------------
        # UNKNOWN FACES
        # -------------------------------------------------

        unknown_faces_count = (
            await rejections_col.count_documents(
                {
                    "employee_id": None
                }
            )
        )

        # -------------------------------------------------
        # RECOGNITION ACCURACY
        # -------------------------------------------------

        recognition_accuracy = (
            await get_recognition_accuracy(
                att_col
            )
        )

        # -------------------------------------------------
        # SYSTEM HEALTH
        # -------------------------------------------------

        camera_status = (
            get_configured_status(
                "CAMERA_STATUS",
                "Online",
            )
        )

        model_status = (
            get_configured_status(
                "MODEL_STATUS",
                "Ready",
            )
        )

        recognition_status = (
            get_configured_status(
                "RECOGNITION_STATUS",
                "Ready",
            )
        )

        # -------------------------------------------------
        # RECENT ACTIVITY
        # -------------------------------------------------

        recent_activity = (
            await get_recent_activity(
                att_col,
                limit=10,
            )
        )

        # -------------------------------------------------
        # LATEST LOGS
        # -------------------------------------------------

        latest_logs = (
            await get_latest_logs(
                att_col,
                limit=10,
            )
        )

        # -------------------------------------------------
        # RESPONSE
        # -------------------------------------------------

        return {

            "status": "success",

            "data": {

                # =========================================
                # SUMMARY
                # =========================================

                "summary": {

                    "total_employees":
                        total_employees,

                    "active_employees":
                        active_employees,

                    "on_leave":
                        on_leave,

                    "unknown_faces_rejected":
                        unknown_faces_count,

                    # REQUIRED SYSTEM STATUS
                    "camera_status":
                        camera_status,

                    "system_status":
                        system_status,

                    "model_status":
                        model_status,

                    "recognition_status":
                        recognition_status,

                    "recognition_accuracy":
                        recognition_accuracy,
                },

                # =========================================
                # TODAY
                # =========================================

                "today": {

                    "date":
                        today_start
                        .date()
                        .isoformat(),

                    "present":
                        present_today,

                    "absent":
                        absent_today,

                    "late":
                        late_today,

                    "on_time":
                        on_time_today,

                    "attendance_percentage":
                        round(
                            attendance_percentage_today,
                            2,
                        ),
                },

                # =========================================
                # WEEKLY
                # =========================================

                "weekly": {

                    "start_date":
                        week_start
                        .date()
                        .isoformat(),

                    "end_date":
                        now.date()
                        .isoformat(),

                    "present":
                        weekly_present,

                    "absent":
                        weekly_absent,

                    "days":
                        weekly_days,
                },

                # =========================================
                # MONTHLY
                # =========================================

                "monthly": {

                    "year":
                        now.year,

                    "month":
                        now.month,

                    "present":
                        monthly_present,

                    "absent":
                        monthly_absent,

                    "attendance_percentage":
                        round(
                            monthly_attendance_percentage,
                            2,
                        ),
                },

                # =========================================
                # RECENT ACTIVITY
                # =========================================

                "recent_activity":
                    recent_activity,

                # =========================================
                # LATEST LOGS
                # =========================================

                "latest_logs":
                    latest_logs,
            },
        }

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail=(
                "Failed to load dashboard "
                f"statistics: {str(exc)}"
            ),
        )


# =========================================================
# ANALYTICS
# =========================================================

@router.get("/analytics")
async def get_attendance_analytics(
    days: int = Query(
        30,
        ge=1,
        le=365,
    )
) -> Dict[str, Any]:

    try:

        att_col = attendance_collection()

        emp_col = employees_collection()

        now = datetime.utcnow()

        start_date = (
            now
            - timedelta(days=days)
        )

        # -------------------------------------------------
        # TOTAL EMPLOYEES
        # -------------------------------------------------

        total_employees = (
            await emp_col.count_documents({})
        )

        daily_stats = []

        # -------------------------------------------------
        # DAILY STATS
        # -------------------------------------------------

        for i in range(days):

            current_date = (
                start_date
                + timedelta(days=i)
            )

            date_string = (
                current_date.date()
                .isoformat()
            )

            present_ids = (
                await get_present_employee_ids(
                    att_col,
                    date_string,
                )
            )

            present = min(
                len(present_ids),
                total_employees,
            )

            absent = max(
                0,
                total_employees
                - present,
            )

            percentage = (
                (
                    present
                    / total_employees
                )
                * 100
                if total_employees > 0
                else 0
            )

            daily_stats.append(
                {
                    "date":
                        date_string,

                    "present":
                        present,

                    "absent":
                        absent,

                    "attendance_percentage":
                        round(
                            percentage,
                            2,
                        ),
                }
            )

        # -------------------------------------------------
        # TRENDS
        # -------------------------------------------------

        avg_attendance = (
            sum(
                item[
                    "attendance_percentage"
                ]
                for item in daily_stats
            )
            / len(daily_stats)
            if daily_stats
            else 0
        )

        best_day = (
            max(
                daily_stats,
                key=lambda x:
                    x[
                        "attendance_percentage"
                    ],
            )
            if daily_stats
            else None
        )

        worst_day = (
            min(
                daily_stats,
                key=lambda x:
                    x[
                        "attendance_percentage"
                    ],
            )
            if daily_stats
            else None
        )

        # -------------------------------------------------
        # TOP ATTENDEES
        # -------------------------------------------------

        top_attendees_pipeline = [

            {
                "$match": {
                    "check_in": {
                        "$gte": start_date
                    }
                }
            },

            {
                "$group": {

                    "_id":
                        "$employee_id",

                    "count": {
                        "$sum": 1
                    },

                    "employee_name": {
                        "$first":
                            "$employee_name"
                    },
                }
            },

            {
                "$sort": {
                    "count": -1
                }
            },

            {
                "$limit": 10
            },
        ]

        top_attendees = (
            await att_col.aggregate(
                top_attendees_pipeline
            ).to_list(10)
        )

        # -------------------------------------------------
        # FREQUENT ABSENTEES
        # -------------------------------------------------

        all_employees = (
            await emp_col.find(
                {},
                {
                    "employee_id": 1,
                    "name": 1,
                },
            ).to_list(None)
        )

        employee_ids = {
            employee.get(
                "employee_id"
            ):
                employee.get(
                    "name"
                )

            for employee in all_employees

            if employee.get(
                "employee_id"
            )
        }

        frequent_absentees = []

        for emp_id, emp_name in (
            employee_ids.items()
        ):

            absent_count = 0

            for i in range(days):

                current_date = (
                    start_date
                    + timedelta(days=i)
                )

                date_string = (
                    current_date.date()
                    .isoformat()
                )

                checkin_exists = (
                    await att_col.count_documents(
                        {
                            "employee_id":
                                emp_id,

                            "date":
                                date_string,

                            "check_in": {
                                "$exists": True,
                                "$ne": None,
                            },
                        },
                        limit=1,
                    )
                )

                if checkin_exists == 0:
                    absent_count += 1

            absence_rate = (
                absent_count
                / days
                * 100
                if days > 0
                else 0
            )

            if absence_rate > 20:

                frequent_absentees.append(
                    {
                        "employee_id":
                            emp_id,

                        "employee_name":
                            emp_name
                            or "Unknown",

                        "absent_days":
                            absent_count,

                        "absence_rate":
                            round(
                                absence_rate,
                                2,
                            ),
                    }
                )

        frequent_absentees.sort(
            key=lambda x:
                x["absent_days"],
            reverse=True,
        )

        # -------------------------------------------------
        # RESPONSE
        # -------------------------------------------------

        return {

            "status": "success",

            "data": {

                "period": {

                    "start_date":
                        start_date
                        .date()
                        .isoformat(),

                    "end_date":
                        now.date()
                        .isoformat(),

                    "days":
                        days,
                },

                "overall": {

                    "average_attendance_percentage":
                        round(
                            avg_attendance,
                            2,
                        ),

                    "best_day":
                        best_day,

                    "worst_day":
                        worst_day,
                },

                "daily_stats":
                    daily_stats,

                "top_attendees": [

                    {
                        "employee_id":
                            employee.get(
                                "_id"
                            ),

                        "employee_name":
                            employee.get(
                                "employee_name"
                            )
                            or "Unknown",

                        "days_present":
                            employee.get(
                                "count",
                                0,
                            ),
                    }

                    for employee
                    in top_attendees
                ],

                "frequent_absentees":
                    frequent_absentees,
            },
        }

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail=(
                "Failed to load attendance "
                f"analytics: {str(exc)}"
            ),
        )