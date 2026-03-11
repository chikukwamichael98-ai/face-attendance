from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any
from app.db import employees_collection
from app.models import Employee, EmployeeCreate, EmployeeUpdate
from datetime import datetime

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
    col = employees_collection()
    doc = await col.find_one({"employee_id": emp_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Employee not found")
    doc["_id"] = str(doc["_id"])
    return doc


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
