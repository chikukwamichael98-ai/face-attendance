from fastapi import APIRouter, HTTPException, Query
from datetime import datetime, timedelta
from app.db import attendance_collection, employees_collection
from typing import Dict, Any, List, Optional

router = APIRouter(prefix="/attendance-history", tags=["attendance-history"])


@router.get("/")
async def get_attendance_history(
    employee_id: Optional[str] = Query(None),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=1000),
    skip: int = Query(0, ge=0)
) -> Dict[str, Any]:
    """
    Get filtered attendance history with various filter options.
    
    Parameters:
    - employee_id: Filter by specific employee
    - start_date: ISO format date (2024-01-01)
    - end_date: ISO format date (2024-01-31)
    - status: Filter by status (check-in, check-out)
    - limit: Number of records to return (max 1000)
    - skip: Number of records to skip (pagination)
    """
    att_col = attendance_collection()
    
    # Build filter
    filters = {}
    
    if employee_id:
        filters["employee_id"] = employee_id
    
    if status and status in ["check-in", "check-out"]:
        filters["status"] = status
    
    # Date range filter
    if start_date or end_date:
        date_filter = {}
        try:
            if start_date:
                start = datetime.fromisoformat(start_date.replace("Z", "+00:00"))
                date_filter["$gte"] = start
            if end_date:
                end = datetime.fromisoformat(end_date.replace("Z", "+00:00"))
                # If only date provided, set to end of day
                if "T" not in end_date:
                    end = end.replace(hour=23, minute=59, second=59)
                date_filter["$lte"] = end
            filters["timestamp"] = date_filter
        except ValueError as e:
            raise HTTPException(status_code=400, detail=f"Invalid date format: {str(e)}")
    
    # Get total count
    total = await att_col.count_documents(filters)
    
    # Get paginated records
    cursor = att_col.find(filters).sort("timestamp", -1).skip(skip).limit(limit)
    records = []
    async for record in cursor:
        record["_id"] = str(record["_id"])
        record["timestamp"] = record["timestamp"].isoformat() if hasattr(record["timestamp"], "isoformat") else str(record["timestamp"])
        records.append(record)
    
    return {
        "status": "success",
        "data": {
            "total": total,
            "skip": skip,
            "limit": limit,
            "records": records
        }
    }


@router.get("/daily-summary/{date}")
async def get_daily_summary(date: str) -> Dict[str, Any]:
    """
    Get summary of attendance for a specific day.
    
    Parameters:
    - date: Date in ISO format (2024-01-15)
    """
    att_col = attendance_collection()
    emp_col = employees_collection()
    
    try:
        target_date = datetime.fromisoformat(date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format. Use ISO format (YYYY-MM-DD)")
    
    day_start = datetime(target_date.year, target_date.month, target_date.day, 0, 0, 0)
    day_end = datetime(target_date.year, target_date.month, target_date.day, 23, 59, 59)
    
    # Get all employees
    all_employees = await emp_col.find({}, {"employee_id": 1, "name": 1, "role": 1, "department": 1}).to_list(None)
    
    # Get attendance records for the day
    day_records = att_col.find({
        "timestamp": {"$gte": day_start, "$lte": day_end}
    }).sort("timestamp", 1)
    
    # Build employee attendance map
    employee_attendance = {}
    async for record in day_records:
        emp_id = record.get("employee_id")
        if emp_id not in employee_attendance:
            employee_attendance[emp_id] = {
                "employee_id": emp_id,
                "employee_name": record.get("employee_name", "Unknown"),
                "check_in": None,
                "check_out": None,
                "status": "absent"
            }
        
        if record.get("status") == "check-in" and not employee_attendance[emp_id]["check_in"]:
            employee_attendance[emp_id]["check_in"] = record["timestamp"].isoformat() if hasattr(record["timestamp"], "isoformat") else str(record["timestamp"])
            employee_attendance[emp_id]["status"] = "present"
        elif record.get("status") == "check-out":
            employee_attendance[emp_id]["check_out"] = record["timestamp"].isoformat() if hasattr(record["timestamp"], "isoformat") else str(record["timestamp"])
    
    # Get present and absent counts
    present = len([e for e in employee_attendance.values() if e["status"] == "present"])
    absent = len(all_employees) - present
    
    # Calculate duration for each employee
    for emp_id, att in employee_attendance.items():
        if att["check_in"] and att["check_out"]:
            check_in_dt = datetime.fromisoformat(att["check_in"].replace("Z", "+00:00")) if isinstance(att["check_in"], str) else att["check_in"]
            check_out_dt = datetime.fromisoformat(att["check_out"].replace("Z", "+00:00")) if isinstance(att["check_out"], str) else att["check_out"]
            duration = check_out_dt - check_in_dt
            hours = duration.total_seconds() / 3600
            att["duration_hours"] = round(hours, 2)
    
    # Get late arrivals
    late_arrivals = []
    for emp_id, att in employee_attendance.items():
        if att["check_in"]:
            emp = next((e for e in all_employees if e.get("employee_id") == emp_id), None)
            if emp and emp.get("shift_start"):
                try:
                    hh, mm = emp["shift_start"].split(":")
                    shift_time = datetime(target_date.year, target_date.month, target_date.day, int(hh), int(mm))
                    check_in_dt = datetime.fromisoformat(att["check_in"].replace("Z", "+00:00")) if isinstance(att["check_in"], str) else att["check_in"]
                    if check_in_dt > shift_time:
                        minutes_late = int((check_in_dt - shift_time).total_seconds() / 60)
                        late_arrivals.append({
                            "employee_id": emp_id,
                            "employee_name": att["employee_name"],
                            "shift_start": emp["shift_start"],
                            "actual_checkin": att["check_in"],
                            "minutes_late": minutes_late
                        })
                except:
                    pass
    
    return {
        "status": "success",
        "data": {
            "date": target_date.date().isoformat(),
            "summary": {
                "total_employees": len(all_employees),
                "present": present,
                "absent": absent,
                "attendance_percentage": round((present / len(all_employees) * 100) if len(all_employees) > 0 else 0, 2),
                "late_arrivals": len(late_arrivals)
            },
            "attendance": list(employee_attendance.values()),
            "late_arrivals": late_arrivals
        }
    }


@router.get("/employee/{employee_id}")
async def get_employee_attendance_history(
    employee_id: str,
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=500),
    skip: int = Query(0, ge=0)
) -> Dict[str, Any]:
    """
    Get detailed attendance history for a specific employee.
    """
    att_col = attendance_collection()
    emp_col = employees_collection()
    
    # Verify employee exists
    employee = await emp_col.find_one({"employee_id": employee_id})
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    # Build filters
    filters = {"employee_id": employee_id}
    
    if start_date or end_date:
        date_filter = {}
        try:
            if start_date:
                start = datetime.fromisoformat(start_date.replace("Z", "+00:00"))
                date_filter["$gte"] = start
            if end_date:
                end = datetime.fromisoformat(end_date.replace("Z", "+00:00"))
                if "T" not in end_date:
                    end = end.replace(hour=23, minute=59, second=59)
                date_filter["$lte"] = end
            filters["timestamp"] = date_filter
        except ValueError as e:
            raise HTTPException(status_code=400, detail=f"Invalid date format: {str(e)}")
    
    # Get total count
    total = await att_col.count_documents(filters)
    
    # Get records
    cursor = att_col.find(filters).sort("timestamp", -1).skip(skip).limit(limit)
    records = []
    async for record in cursor:
        record["_id"] = str(record["_id"])
        record["timestamp"] = record["timestamp"].isoformat() if hasattr(record["timestamp"], "isoformat") else str(record["timestamp"])
        records.append(record)
    
    # Calculate statistics
    total_days = 0
    present_days = 0
    if start_date and end_date:
        try:
            start = datetime.fromisoformat(start_date.replace("Z", "+00:00"))
            end = datetime.fromisoformat(end_date.replace("Z", "+00:00"))
            total_days = (end - start).days + 1
            
            # Count days with at least one check-in
            days_with_checkin = await att_col.aggregate([
                {"$match": {
                    "employee_id": employee_id,
                    "status": "check-in",
                    "timestamp": {"$gte": start, "$lte": end}
                }},
                {"$group": {
                    "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$timestamp"}}
                }},
                {"$count": "count"}
            ]).to_list(1)
            present_days = days_with_checkin[0]["count"] if days_with_checkin else 0
        except:
            pass
    
    return {
        "status": "success",
        "data": {
            "employee": {
                "employee_id": employee.get("employee_id"),
                "name": employee.get("name"),
                "role": employee.get("role"),
                "department": employee.get("department")
            },
            "statistics": {
                "total_records": total,
                "total_days_in_period": total_days,
                "days_present": present_days,
                "days_absent": max(0, total_days - present_days) if total_days > 0 else 0,
                "attendance_percentage": round((present_days / total_days * 100) if total_days > 0 else 0, 2)
            },
            "records": records,
            "pagination": {
                "skip": skip,
                "limit": limit,
                "total": total
            }
        }
    }


@router.post("/manual-entry")
async def add_manual_attendance_entry(
    employee_id: str = Query(...),
    timestamp_str: str = Query(...),
    status: str = Query(...),
    notes: Optional[str] = Query(None)
) -> Dict[str, Any]:
    """
    Manually add an attendance record. Use with caution and ensure proper authorization.
    """
    if status not in ["check-in", "check-out"]:
        raise HTTPException(status_code=400, detail="Status must be 'check-in' or 'check-out'")
    
    emp_col = employees_collection()
    att_col = attendance_collection()
    
    # Verify employee exists
    employee = await emp_col.find_one({"employee_id": employee_id})
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    try:
        timestamp = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid timestamp format. Use ISO format")
    
    record = {
        "employee_id": employee_id,
        "employee_name": employee.get("name", "Unknown"),
        "timestamp": timestamp,
        "status": status,
        "confidence": 1.0,
        "notes": notes or "Manual entry",
        "manual_entry": True
    }
    
    result = await att_col.insert_one(record)
    record["_id"] = str(result.inserted_id)
    record["timestamp"] = record["timestamp"].isoformat()
    
    return {
        "status": "success",
        "message": "Attendance record added manually",
        "data": record
    }
