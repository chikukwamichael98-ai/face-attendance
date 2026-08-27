from fastapi import APIRouter, HTTPException, Query
from typing import List, Dict, Any, Optional
from app.db import employees_collection, attendance_collection
from app.models import Employee, EmployeeCreate, EmployeeUpdate
from datetime import datetime, timedelta

router = APIRouter(prefix="/employees", tags=["employees"])


@router.get("/", response_model=List[Dict[str, Any]])
async def list_employees() -> List[Dict[str, Any]]:
    """Get all employees (without embeddings for performance)."""
    col = employees_collection()
    cursor = col.find({}, {"embedding": 0})
    docs = []
    async for d in cursor:
        d["_id"] = str(d["_id"])
        docs.append(d)
    return docs


@router.get("/{emp_id}")
async def get_employee(emp_id: str):
    """Get employee by employee_id."""

    emp_col = employees_collection()
    att_col = attendance_collection()

    doc = await emp_col.find_one({"employee_id": emp_id})

    if not doc:
        raise HTTPException(status_code=404, detail="Employee not found")

    now = datetime.utcnow()
    today_start = datetime(now.year, now.month, now.day)
    today_end = today_start + timedelta(days=1)

    attendance = await att_col.find_one({
        "employee_id": emp_id,
        "check_in": {"$gte": today_start, "$lt": today_end}
    })


    hours_worked = "--"

    if attendance:

        check_in = attendance.get("check_in")
        check_out = attendance.get("check_out")

        if check_in:

            end_time = check_out if check_out else datetime.utcnow()

            duration = end_time - check_in

            total_seconds = int(duration.total_seconds())

            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60

            hours_worked = f"{hours}h {minutes}m"

    doc["hours_worked"] = hours_worked

    doc["_id"] = str(doc["_id"])

    return doc


@router.get("/profile/{emp_id}")
async def get_employee_profile(emp_id: str, days: int = Query(30, ge=1, le=365)) -> Dict[str, Any]:
    """
    Get detailed employee profile including attendance summary and statistics.
    """
    col = employees_collection()
    att_col = attendance_collection()
    
    # Get employee info
    employee = await col.find_one({"employee_id": emp_id})
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    employee["_id"] = str(employee["_id"])
    
    # Calculate attendance statistics for the specified period
    now = datetime.utcnow()
    start_date = now - timedelta(days=days)
    
    # Count check-ins
    checkin_count = await att_col.count_documents({
        "employee_id": emp_id,
        "check_in": {"$gte": start_date}
    })
    
    # Count check-outs
    checkout_count = await att_col.count_documents({
        "employee_id": emp_id,
        "check_out": {"$gte": start_date}
    })
    
    # Get unique days with attendance
    days_present_pipeline = [
        {"$match": {
            "employee_id": emp_id,
            "check_in": {"$gte": start_date}
        }},
        {"$group": {
            "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$check_in"}}
        }},
        {"$count": "count"}
    ]
    days_present_result = await att_col.aggregate(days_present_pipeline).to_list(1)
    days_present = days_present_result[0]["count"] if days_present_result else 0
    
    # Get average attendance duration
    avg_duration_pipeline = [
        {"$match": {
            "employee_id": emp_id,
            "check_in": {"$gte": start_date}
        }},
        {"$group": {
            "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$check_in"}},
            "checkins": {"$push": {"time": "$check_in", "status": "$status"}},
            "count": {"$sum": 1}
        }},
        {"$limit": 10}  # Get last 10 days
    ]
    
    # Recent attendance
    recent_attendance = []
    recent_cursor = att_col.find({
        "employee_id": emp_id
    }).sort("date", -1).limit(20)
    
    async for record in recent_cursor:
        record["_id"] = str(record["_id"])
        if record.get("check_in") and hasattr(record["check_in"], "isoformat"):
            record["check_in"] = record["check_in"].isoformat()
        elif record.get("check_in"):
            record["check_in"] = str(record["check_in"])
        if record.get("check_out") and hasattr(record["check_out"], "isoformat"):
            record["check_out"] = record["check_out"].isoformat()
        elif record.get("check_out"):
            record["check_out"] = str(record["check_out"])
        recent_attendance.append(record)
    
    # Get today's attendance
    today_start = datetime(now.year, now.month, now.day, 0, 0, 0)
    today_end = datetime(now.year, now.month, now.day, 23, 59, 59)
    
    today_checkin = await att_col.find_one({
        "employee_id": emp_id,
        "date": today_start.date().isoformat(),
        "check_in": {"$exists": True, "$ne": None}
    })
    
    today_checkout = await att_col.find_one({
        "employee_id": emp_id,
        "date": today_start.date().isoformat(),
        "check_out": {"$exists": True, "$ne": None}
    })
    
    today_status = "absent"
    if today_checkin:
        today_status = "present"
        if today_checkout:
            today_status = "checked_out"
    
    return {
        "status": "success",
        "data": {
            "profile": {
                "_id": employee["_id"],
                "employee_id": employee.get("employee_id"),
                "name": employee.get("name"),
                "role": employee.get("role"),
                "department": employee.get("department"),
                "email": employee.get("email"),
                "phone": employee.get("phone"),
                "employment_status": employee.get("employment_status"),
                "leave_status": employee.get("leave_status"),
                "shift_start": employee.get("shift_start"),
                "shift_end": employee.get("shift_end"),
                "created_at": employee.get("created_at"),
                "updated_at": employee.get("updated_at")
            },
            "attendance_summary": {
                "period_days": days,
                "days_present": days_present,
                "check_ins": checkin_count,
                "check_outs": checkout_count,
                "attendance_percentage": round((days_present / days * 100) if days > 0 else 0, 2)
            },
            "today": {
                "status": today_status,
                "check_in_time": today_checkin["check_in"].isoformat() if today_checkin and today_checkin.get("check_in") and hasattr(today_checkin["check_in"], "isoformat") else (str(today_checkin["check_in"]) if today_checkin and today_checkin.get("check_in") else None),
                "check_out_time": today_checkout["check_out"].isoformat() if today_checkout and today_checkout.get("check_out") and hasattr(today_checkout["check_out"], "isoformat") else (str(today_checkout["check_out"]) if today_checkout and today_checkout.get("check_out") else None)
            },
            "recent_attendance": recent_attendance
        }
    }


@router.post("/", status_code=201)
async def create_employee(employee: EmployeeCreate):
    """Create a new employee."""
    col = employees_collection()
    
    # Check if employee_id already exists
    existing = await col.find_one({"employee_id": employee.employee_id})
    if existing:
        raise HTTPException(status_code=400, detail="Employee ID already exists")
    
    # Prepare employee document
    timestamp = datetime.utcnow().isoformat()
    emp_doc = employee.dict()
    emp_doc["created_at"] = timestamp
    emp_doc["updated_at"] = timestamp
    emp_doc["label"] = None
    emp_doc["total_training_samples"] = 0
    
    # Insert into database
    result = await col.insert_one(emp_doc)
    emp_doc["_id"] = str(result.inserted_id)
    
    return {
        "status": "success",
        "message": "Employee created successfully",
        "employee_id": employee.employee_id,
        "data": emp_doc
    }


@router.put("/{emp_id}")
async def update_employee(emp_id: str, employee: EmployeeUpdate):
    """Update employee information."""
    col = employees_collection()
    
    # Check if employee exists
    existing = await col.find_one({"employee_id": emp_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    # Prepare update data (only include fields that are not None)
    update_data = {k: v for k, v in employee.dict().items() if v is not None}
    
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")
    
    update_data["updated_at"] = datetime.utcnow().isoformat()
    
    # Update employee
    await col.update_one(
        {"employee_id": emp_id},
        {"$set": update_data}
    )
    
    # Get updated document
    updated_doc = await col.find_one({"employee_id": emp_id})
    updated_doc["_id"] = str(updated_doc["_id"])
    
    return {
        "status": "success",
        "message": "Employee updated successfully",
        "employee_id": emp_id,
        "data": updated_doc
    }


@router.delete("/{emp_id}")
async def delete_employee(emp_id: str):
    """Delete an employee."""
    col = employees_collection()
    
    # Check if employee exists
    existing = await col.find_one({"employee_id": emp_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    # Delete employee
    result = await col.delete_one({"employee_id": emp_id})
    
    return {
        "status": "success",
        "message": "Employee deleted successfully",
        "employee_id": emp_id,
        "deleted_count": result.deleted_count
    }
