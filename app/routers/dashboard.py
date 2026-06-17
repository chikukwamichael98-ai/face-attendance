from fastapi import APIRouter, HTTPException, Query
from datetime import datetime, timedelta
from app.db import employees_collection, attendance_collection, face_rejections_collection
from typing import Dict, Any, List

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/statistics")
async def get_dashboard_statistics() -> Dict[str, Any]:
    """
    Get comprehensive dashboard statistics including attendance summary,
    employee stats, and attendance analytics.
    """
    emp_col = employees_collection()
    att_col = attendance_collection()
    rejections_col = face_rejections_collection()
    
    # Get current date and time
    now = datetime.utcnow()
    today_start = datetime(now.year, now.month, now.day, 0, 0, 0)
    today_end = datetime(now.year, now.month, now.day, 23, 59, 59)
    
    week_start = today_start - timedelta(days=now.weekday())
    week_end = week_start + timedelta(days=6, hours=23, minutes=59, seconds=59)
    
    month_start = datetime(now.year, now.month, 1, 0, 0, 0)
    if now.month == 12:
        month_end = datetime(now.year + 1, 1, 1, 0, 0, 0) - timedelta(seconds=1)
    else:
        month_end = datetime(now.year, now.month + 1, 1, 0, 0, 0) - timedelta(seconds=1)
    
    # Total employees
    total_employees = await emp_col.count_documents({})
    
    # Active employees (not on leave, not terminated)
    active_employees = await emp_col.count_documents({
        "employment_status": {"$in": ["active", "probation"]},
        "leave_status": "none"
    })
    
    # Present today (at least one check-in)
    present_today_pipeline = [
    {
        "$match": {
            "timestamp": {"$gte": today_start, "$lte": today_end},
            "status": "check-in"
        }
    },
    {
        "$group": {
            "_id": "$employee_id"
        }
    },
    {
        "$count": "count"
    }
]

    present_today_result = await att_col.aggregate(
    present_today_pipeline
).to_list(1)

    present_today = (
    present_today_result[0]["count"]
    if present_today_result
    else 0
)
    

    
    # Absent today (on active shift but no check-in)
    absent_today = active_employees - present_today
    
    # Late today (check-in after shift start time)
    late_today = 0
    shift_late_pipeline = [
        {"$match": {
            "timestamp": {"$gte": today_start, "$lte": today_end},
            "status": "check-in"
        }},
        {"$lookup": {
            "from": "employees",
            "localField": "employee_id",
            "foreignField": "employee_id",
            "as": "employee"
        }},
        {"$unwind": "$employee"},
        {"$group": {
            "_id": "$employee_id",
            "first_checkin": {"$min": "$timestamp"},
            "shift_start": {"$first": "$employee.shift_start"}
        }}
    ]
    async for record in att_col.aggregate(shift_late_pipeline):
        shift_start = record.get("shift_start")
        first_checkin = record.get("first_checkin")
        if shift_start and first_checkin:
            try:
                hh, mm = shift_start.split(":")
                shift_time = datetime(first_checkin.year, first_checkin.month, first_checkin.day, int(hh), int(mm))
                if first_checkin > shift_time:
                    late_today += 1
            except:
                pass
    
    # On time today
    on_time_today = present_today - late_today
    
    # Attendance percentage today
    attendance_percentage_today = (present_today / active_employees * 100) if active_employees > 0 else 0
    
    # Weekly stats
    weekly_pipeline = [
        {"$match": {
            "timestamp": {"$gte": week_start, "$lte": week_end},
            "status": "check-in"
        }},
        {"$group": {"_id": "$employee_id"}},
        {"$count": "count"}
    ]
    weekly_present_result = await att_col.aggregate(weekly_pipeline).to_list(1)
    weekly_present = weekly_present_result[0]["count"] if weekly_present_result else 0
    weekly_absent = (active_employees * 5) - weekly_present  # Assuming 5-day work week
    
    # Monthly stats
    monthly_pipeline = [
        {"$match": {
            "timestamp": {"$gte": month_start, "$lte": month_end},
            "status": "check-in"
        }},
        {"$group": {"_id": "$employee_id"}},
        {"$count": "count"}
    ]
    monthly_present_result = await att_col.aggregate(monthly_pipeline).to_list(1)
    monthly_present = monthly_present_result[0]["count"] if monthly_present_result else 0
    
    # Estimate working days in month (rough calculation)
    working_days = len([d for d in range(1, 32) if datetime(now.year, now.month, d if d <= 28 else 28).weekday() < 5])
    monthly_absent = (active_employees * working_days) - monthly_present
    monthly_attendance_percentage = (monthly_present / (active_employees * working_days) * 100) if active_employees * working_days > 0 else 0
    
    # Unknown faces rejected
    unknown_faces_count = await rejections_col.count_documents({"employee_id": None})
    
    # Employees on leave
    on_leave = await emp_col.count_documents({"leave_status": {"$ne": "none"}})
    
    # Recent activity
    recent_activity = []
    recent_cursor = att_col.find().sort("timestamp", -1).limit(10)
    async for record in recent_cursor:
        record["_id"] = str(record["_id"])
        record["timestamp"] = record["timestamp"].isoformat() if hasattr(record["timestamp"], "isoformat") else str(record["timestamp"])
        recent_activity.append({
            "employee_id": record.get("employee_id"),
            "employee_name": record.get("employee_name"),
            "timestamp": record["timestamp"],
            "status": record.get("status")
        })
    
    return {
        "status": "success",
        "data": {
            "summary": {
                "total_employees": total_employees,
                "active_employees": active_employees,
                "on_leave": on_leave,
                "unknown_faces_rejected": unknown_faces_count
            },
            "today": {
                "date": today_start.date().isoformat(),
                "present": present_today,
                "absent": absent_today,
                "late": late_today,
                "on_time": on_time_today,
                "attendance_percentage": round(attendance_percentage_today, 2)
            },
            "weekly": {
                "start_date": week_start.date().isoformat(),
                "end_date": week_end.date().isoformat(),
                "present": weekly_present,
                "absent": weekly_absent
            },
            "monthly": {
                "year": now.year,
                "month": now.month,
                "present": monthly_present,
                "absent": monthly_absent,
                "attendance_percentage": round(monthly_attendance_percentage, 2)
            },
            "recent_activity": recent_activity
        }
    }


@router.get("/analytics")
async def get_attendance_analytics(days: int = Query(30, ge=1, le=365)) -> Dict[str, Any]:
    """
    Get detailed attendance analytics for the specified number of days.
    """
    att_col = attendance_collection()
    emp_col = employees_collection()
    
    now = datetime.utcnow()
    start_date = now - timedelta(days=days)
    
    total_employees = await emp_col.count_documents({})
    
    # Daily attendance data
    daily_stats = []
    for i in range(days):
        current_date = start_date + timedelta(days=i)
        day_start = datetime(current_date.year, current_date.month, current_date.day, 0, 0, 0)
        day_end = datetime(current_date.year, current_date.month, current_date.day, 23, 59, 59)
        
        # Count unique employees who checked in
        daily_present_pipeline = [
            {"$match": {
                "timestamp": {"$gte": day_start, "$lte": day_end},
                "status": "check-in"
            }},
            {"$group": {"_id": "$employee_id"}},
            {"$count": "count"}
        ]
        daily_present_result = await att_col.aggregate(daily_present_pipeline).to_list(1)
        present = daily_present_result[0]["count"] if daily_present_result else 0
        
        absent = total_employees - present
        
        daily_stats.append({
            "date": current_date.date().isoformat(),
            "present": present,
            "absent": absent,
            "attendance_percentage": round((present / total_employees * 100) if total_employees > 0 else 0, 2)
        })
    
    # Calculate trends
    avg_attendance = sum([d["attendance_percentage"] for d in daily_stats]) / len(daily_stats) if daily_stats else 0
    
    # Find best and worst days
    best_day = max(daily_stats, key=lambda x: x["attendance_percentage"]) if daily_stats else None
    worst_day = min(daily_stats, key=lambda x: x["attendance_percentage"]) if daily_stats else None
    
    # Top attendees
    top_attendees_pipeline = [
        {"$match": {"timestamp": {"$gte": start_date}, "status": "check-in"}},
        {"$group": {
            "_id": "$employee_id",
            "count": {"$sum": 1},
            "employee_name": {"$first": "$employee_name"}
        }},
        {"$sort": {"count": -1}},
        {"$limit": 10}
    ]
    top_attendees = await att_col.aggregate(top_attendees_pipeline).to_list(10)
    
    # Frequent absences
    all_employees = await emp_col.find({}, {"employee_id": 1, "name": 1}).to_list(None)
    employee_ids = {e.get("employee_id"): e.get("name") for e in all_employees}
    
    frequent_absentees = []
    for emp_id, emp_name in list(employee_ids.items())[:10]:
        absent_count = 0
        for i in range(days):
            current_date = start_date + timedelta(days=i)
            day_start = datetime(current_date.year, current_date.month, current_date.day, 0, 0, 0)
            day_end = datetime(current_date.year, current_date.month, current_date.day, 23, 59, 59)
            
            checkin_exists = await att_col.count_documents({
                "employee_id": emp_id,
                "timestamp": {"$gte": day_start, "$lte": day_end},
                "status": "check-in"
            })
            
            if checkin_exists == 0:
                absent_count += 1
        
        if absent_count > days * 0.2:  # If absent more than 20% of days
            frequent_absentees.append({
                "employee_id": emp_id,
                "employee_name": emp_name,
                "absent_days": absent_count,
                "absence_rate": round((absent_count / days * 100), 2)
            })
    
    frequent_absentees.sort(key=lambda x: x["absent_days"], reverse=True)
    
    return {
        "status": "success",
        "data": {
            "period": {
                "start_date": start_date.date().isoformat(),
                "end_date": now.date().isoformat(),
                "days": days
            },
            "overall": {
                "average_attendance_percentage": round(avg_attendance, 2),
                "best_day": best_day,
                "worst_day": worst_day
            },
            "daily_stats": daily_stats,
            "top_attendees": [
                {
                    "employee_id": t["_id"],
                    "employee_name": t.get("employee_name", "Unknown"),
                    "days_present": t["count"]
                }
                for t in top_attendees
            ],
            "frequent_absentees": frequent_absentees
        }
    }
