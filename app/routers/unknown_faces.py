from fastapi import APIRouter, HTTPException, Query, UploadFile, File
from datetime import datetime
from app.db import face_rejections_collection, employees_collection
from typing import Dict, Any, Optional
from app.models import FaceRejectionUpdate
import base64
from pathlib import Path

router = APIRouter(prefix="/unknown-faces", tags=["unknown-faces"])


@router.get("/")
async def list_unknown_faces(
    processed: Optional[bool] = Query(None),
    limit: int = Query(100, ge=1, le=1000),
    skip: int = Query(0, ge=0)
) -> Dict[str, Any]:
    """
    List unknown faces (unrecognized face rejections).
    
    Parameters:
    - processed: Filter by processed status (True/False)
    - limit: Number of records to return
    - skip: Number of records to skip (pagination)
    """
    col = face_rejections_collection()
    
    filters = {"employee_id": None}
    if processed is not None:
        filters["marked_as_processed"] = processed
    
    total = await col.count_documents(filters)
    
    cursor = col.find(filters).sort("timestamp", -1).skip(skip).limit(limit)
    records = []
    async for record in cursor:
        record["_id"] = str(record["_id"])
        record["timestamp"] = record["timestamp"].isoformat() if hasattr(record["timestamp"], "isoformat") else str(record["timestamp"])
        records.append(record)
    
    return {
        "status": "success",
        "data": {
            "total": total,
            "unprocessed": await col.count_documents({"employee_id": None, "marked_as_processed": False}),
            "processed": await col.count_documents({"employee_id": None, "marked_as_processed": True}),
            "skip": skip,
            "limit": limit,
            "records": records
        }
    }


@router.get("/{rejection_id}")
async def get_unknown_face_details(rejection_id: str) -> Dict[str, Any]:
    """
    Get detailed information about a specific unknown face.
    """
    col = face_rejections_collection()
    
    from bson import ObjectId
    try:
        record = await col.find_one({"_id": ObjectId(rejection_id)})
    except:
        record = await col.find_one({"_id": rejection_id})
    
    if not record:
        raise HTTPException(status_code=404, detail="Unknown face record not found")
    
    record["_id"] = str(record["_id"])
    record["timestamp"] = record["timestamp"].isoformat() if hasattr(record["timestamp"], "isoformat") else str(record["timestamp"])
    
    return {
        "status": "success",
        "data": record
    }


@router.put("/{rejection_id}")
async def update_unknown_face(
    rejection_id: str,
    update: FaceRejectionUpdate
) -> Dict[str, Any]:
    """
    Update an unknown face record (mark as processed, add notes, etc.).
    """
    col = face_rejections_collection()
    
    from bson import ObjectId
    try:
        obj_id = ObjectId(rejection_id)
    except:
        obj_id = rejection_id
    
    # Get existing record
    existing = await col.find_one({"_id": obj_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Unknown face record not found")
    
    # Prepare update data
    update_data = {}
    if update.notes is not None:
        update_data["notes"] = update.notes
    if update.marked_as_processed is not None:
        update_data["marked_as_processed"] = update.marked_as_processed
    
    update_data["updated_at"] = datetime.utcnow()
    
    # Update record
    await col.update_one({"_id": obj_id}, {"$set": update_data})
    
    # Get updated record
    updated = await col.find_one({"_id": obj_id})
    updated["_id"] = str(updated["_id"])
    updated["timestamp"] = updated["timestamp"].isoformat() if hasattr(updated["timestamp"], "isoformat") else str(updated["timestamp"])
    if "updated_at" in updated:
        updated["updated_at"] = updated["updated_at"].isoformat() if hasattr(updated["updated_at"], "isoformat") else str(updated["updated_at"])
    
    return {
        "status": "success",
        "message": "Unknown face record updated",
        "data": updated
    }


@router.post("/{rejection_id}/assign-employee")
async def assign_employee_to_unknown_face(
    rejection_id: str,
    employee_id: str = Query(...)
) -> Dict[str, Any]:
    """
    Assign an unknown face to a known employee.
    """
    col = face_rejections_collection()
    emp_col = employees_collection()
    
    # Verify employee exists
    employee = await emp_col.find_one({"employee_id": employee_id})
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    from bson import ObjectId
    try:
        obj_id = ObjectId(rejection_id)
    except:
        obj_id = rejection_id
    
    # Get existing record
    existing = await col.find_one({"_id": obj_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Unknown face record not found")
    
    # Update with employee assignment
    update_data = {
        "employee_id": employee_id,
        "employee_name": employee.get("name", "Unknown"),
        "marked_as_processed": True,
        "updated_at": datetime.utcnow()
    }
    
    await col.update_one({"_id": obj_id}, {"$set": update_data})
    
    # Get updated record
    updated = await col.find_one({"_id": obj_id})
    updated["_id"] = str(updated["_id"])
    updated["timestamp"] = updated["timestamp"].isoformat() if hasattr(updated["timestamp"], "isoformat") else str(updated["timestamp"])
    if "updated_at" in updated:
        updated["updated_at"] = updated["updated_at"].isoformat() if hasattr(updated["updated_at"], "isoformat") else str(updated["updated_at"])
    
    return {
        "status": "success",
        "message": "Unknown face assigned to employee",
        "data": updated
    }


@router.delete("/{rejection_id}")
async def delete_unknown_face(rejection_id: str) -> Dict[str, Any]:
    """
    Delete an unknown face record.
    """
    col = face_rejections_collection()
    
    from bson import ObjectId
    try:
        obj_id = ObjectId(rejection_id)
    except:
        obj_id = rejection_id
    
    result = await col.delete_one({"_id": obj_id})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Unknown face record not found")
    
    return {
        "status": "success",
        "message": "Unknown face record deleted",
        "deleted_count": result.deleted_count
    }


@router.post("/upload")
async def upload_unknown_face(
    file: UploadFile = File(...),
    notes: Optional[str] = Query(None)
) -> Dict[str, Any]:
    """
    Upload an image of an unknown face for manual review and assignment.
    """
    col = face_rejections_collection()
    
    # Read file
    contents = await file.read()
    
    # Store image and create record
    # For production, store in S3 or similar service
    # Here we'll just create a reference
    timestamp = datetime.utcnow()
    
    record = {
        "employee_id": None,
        "timestamp": timestamp,
        "confidence": 0.0,
        "image_filename": file.filename,
        "image_size": len(contents),
        "notes": notes or "Uploaded for manual review",
        "marked_as_processed": False,
        "image_path": f"unknown_faces/{timestamp.isoformat()}_{file.filename}"
    }
    
    result = await col.insert_one(record)
    record["_id"] = str(result.inserted_id)
    record["timestamp"] = record["timestamp"].isoformat()
    
    return {
        "status": "success",
        "message": "Unknown face image uploaded",
        "data": record
    }


@router.get("/stats/summary")
async def get_unknown_faces_summary() -> Dict[str, Any]:
    """
    Get summary statistics about unknown faces.
    """
    col = face_rejections_collection()
    
    total_unknown = await col.count_documents({"employee_id": None})
    unprocessed = await col.count_documents({
        "employee_id": None,
        "marked_as_processed": False
    })
    processed = await col.count_documents({
        "employee_id": None,
        "marked_as_processed": True
    })
    
    # Get average confidence of unknown faces
    avg_confidence_result = await col.aggregate([
        {"$match": {"employee_id": None}},
        {"$group": {
            "_id": None,
            "avg_confidence": {"$avg": "$confidence"}
        }}
    ]).to_list(1)
    
    avg_confidence = avg_confidence_result[0]["avg_confidence"] if avg_confidence_result else 0
    
    # Get recent unknown faces
    recent_unknown = []
    cursor = col.find({"employee_id": None}).sort("timestamp", -1).limit(5)
    async for record in cursor:
        record["_id"] = str(record["_id"])
        record["timestamp"] = record["timestamp"].isoformat() if hasattr(record["timestamp"], "isoformat") else str(record["timestamp"])
        recent_unknown.append(record)
    
    return {
        "status": "success",
        "data": {
            "total_unknown_faces": total_unknown,
            "unprocessed": unprocessed,
            "processed": processed,
            "average_confidence": round(avg_confidence, 4),
            "recent_unknown_faces": recent_unknown
        }
    }
