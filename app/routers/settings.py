from fastapi import APIRouter, HTTPException, Query
from datetime import datetime
from app.db import system_settings_collection, audit_logs_collection
from app.models import SystemSettingsUpdate
from typing import Dict, Any, Optional
import json

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("/")
async def list_all_settings() -> Dict[str, Any]:
    """
    Get all system settings.
    """
    col = system_settings_collection()
    
    cursor = col.find({}).sort("key", 1)
    settings = {}
    
    async for setting in cursor:
        key = setting.get("key")
        settings[key] = {
            "value": setting.get("value"),
            "description": setting.get("description"),
            "data_type": setting.get("data_type", "string"),
            "updated_at": setting.get("updated_at").isoformat() if hasattr(setting.get("updated_at"), "isoformat") else str(setting.get("updated_at"))
        }
    
    return {
        "status": "success",
        "data": settings
    }


@router.get("/{key}")
async def get_setting(key: str) -> Dict[str, Any]:
    """
    Get a specific setting by key.
    """
    col = system_settings_collection()
    
    setting = await col.find_one({"key": key})
    if not setting:
        raise HTTPException(status_code=404, detail=f"Setting '{key}' not found")
    
    return {
        "status": "success",
        "data": {
            "key": key,
            "value": setting.get("value"),
            "description": setting.get("description"),
            "data_type": setting.get("data_type", "string"),
            "updated_at": setting.get("updated_at").isoformat() if hasattr(setting.get("updated_at"), "isoformat") else str(setting.get("updated_at"))
        }
    }


@router.post("/{key}")
async def create_or_update_setting(
    key: str,
    update: SystemSettingsUpdate,
    user_id: Optional[str] = Query(None)
) -> Dict[str, Any]:
    """
    Create or update a system setting.
    """
    col = system_settings_collection()
    audit_col = audit_logs_collection()
    
    # Get existing setting if it exists
    existing = await col.find_one({"key": key})
    
    # Determine data type
    value = update.value
    if isinstance(value, bool):
        data_type = "boolean"
    elif isinstance(value, (int, float)):
        data_type = "number"
    elif isinstance(value, dict):
        data_type = "json"
    else:
        data_type = "string"
    
    now = datetime.utcnow()
    
    # Prepare setting document
    setting_data = {
        "key": key,
        "value": value,
        "description": update.description,
        "data_type": data_type,
        "updated_at": now
    }
    
    if existing:
        # Log the change
        old_value = existing.get("value")
        await audit_col.insert_one({
            "action": "update",
            "entity_type": "setting",
            "entity_id": key,
            "user_id": user_id or "system",
            "changes": {
                "old_value": old_value,
                "new_value": value
            },
            "timestamp": now
        })
        
        # Update setting
        await col.update_one({"key": key}, {"$set": setting_data})
        message = "Setting updated"
    else:
        # Log the creation
        await audit_col.insert_one({
            "action": "create",
            "entity_type": "setting",
            "entity_id": key,
            "user_id": user_id or "system",
            "changes": {"new_value": value},
            "timestamp": now
        })
        
        # Create setting
        await col.insert_one(setting_data)
        message = "Setting created"
    
    return {
        "status": "success",
        "message": message,
        "data": {
            "key": key,
            "value": value,
            "description": update.description,
            "data_type": data_type,
            "updated_at": now.isoformat()
        }
    }


@router.delete("/{key}")
async def delete_setting(key: str, user_id: Optional[str] = Query(None)) -> Dict[str, Any]:
    """
    Delete a system setting.
    """
    col = system_settings_collection()
    audit_col = audit_logs_collection()
    
    # Get existing setting
    existing = await col.find_one({"key": key})
    if not existing:
        raise HTTPException(status_code=404, detail=f"Setting '{key}' not found")
    
    # Log the deletion
    await audit_col.insert_one({
        "action": "delete",
        "entity_type": "setting",
        "entity_id": key,
        "user_id": user_id or "system",
        "changes": {"old_value": existing.get("value")},
        "timestamp": datetime.utcnow()
    })
    
    # Delete setting
    result = await col.delete_one({"key": key})
    
    return {
        "status": "success",
        "message": "Setting deleted",
        "deleted_count": result.deleted_count
    }


@router.get("/attendance/shift-start")
async def get_default_shift_start() -> Dict[str, Any]:
    """Get default shift start time"""
    col = system_settings_collection()
    setting = await col.find_one({"key": "default_shift_start"})
    
    if not setting:
        # Return default if not set
        return {
            "status": "success",
            "data": {"value": "09:00"}
        }
    
    return {
        "status": "success",
        "data": {"value": setting.get("value", "09:00")}
    }


@router.get("/attendance/shift-end")
async def get_default_shift_end() -> Dict[str, Any]:
    """Get default shift end time"""
    col = system_settings_collection()
    setting = await col.find_one({"key": "default_shift_end"})
    
    if not setting:
        # Return default if not set
        return {
            "status": "success",
            "data": {"value": "17:00"}
        }
    
    return {
        "status": "success",
        "data": {"value": setting.get("value", "17:00")}
    }


@router.get("/recognition/threshold")
async def get_recognition_threshold() -> Dict[str, Any]:
    """Get face recognition confidence threshold"""
    col = system_settings_collection()
    setting = await col.find_one({"key": "recognition_confidence_threshold"})
    
    if not setting:
        # Return default if not set
        return {
            "status": "success",
            "data": {"value": 0.6}
        }
    
    return {
        "status": "success",
        "data": {"value": setting.get("value", 0.6)}
    }


@router.get("/recognition/duplicate-interval")
async def get_duplicate_interval() -> Dict[str, Any]:
    """Get duplicate check-in prevention interval (in seconds)"""
    col = system_settings_collection()
    setting = await col.find_one({"key": "duplicate_check_interval_seconds"})
    
    if not setting:
        # Return default if not set
        return {
            "status": "success",
            "data": {"value": 30}
        }
    
    return {
        "status": "success",
        "data": {"value": setting.get("value", 30)}
    }


@router.get("/notifications/enabled")
async def get_notifications_enabled() -> Dict[str, Any]:
    """Check if notifications are enabled"""
    col = system_settings_collection()
    setting = await col.find_one({"key": "notifications_enabled"})
    
    if not setting:
        return {
            "status": "success",
            "data": {"value": True}
        }
    
    return {
        "status": "success",
        "data": {"value": setting.get("value", True)}
    }


@router.get("/attendance/late-grace-minutes")
async def get_late_grace_minutes() -> Dict[str, Any]:
    """Get grace period for late arrivals (in minutes)"""
    col = system_settings_collection()
    setting = await col.find_one({"key": "late_grace_minutes"})
    
    if not setting:
        return {
            "status": "success",
            "data": {"value": 10}
        }
    
    return {
        "status": "success",
        "data": {"value": setting.get("value", 10)}
    }


@router.post("/initialize-defaults")
async def initialize_default_settings() -> Dict[str, Any]:
    """
    Initialize system with default settings.
    Use this endpoint to set up the system for the first time.
    """
    col = system_settings_collection()
    
    defaults = [
        {
            "key": "default_shift_start",
            "value": "09:00",
            "description": "Default employee shift start time",
            "data_type": "string"
        },
        {
            "key": "default_shift_end",
            "value": "17:00",
            "description": "Default employee shift end time",
            "data_type": "string"
        },
        {
            "key": "recognition_confidence_threshold",
            "value": 0.6,
            "description": "Minimum confidence score for face recognition",
            "data_type": "number"
        },
        {
            "key": "duplicate_check_interval_seconds",
            "value": 30,
            "description": "Seconds to wait before allowing duplicate check-in",
            "data_type": "number"
        },
        {
            "key": "notifications_enabled",
            "value": True,
            "description": "Enable/disable attendance notifications",
            "data_type": "boolean"
        },
        {
            "key": "late_grace_minutes",
            "value": 10,
            "description": "Grace period for late arrivals in minutes",
            "data_type": "number"
        },
        {
            "key": "system_name",
            "value": "Face Attendance System",
            "description": "System display name",
            "data_type": "string"
        },
        {
            "key": "system_timezone",
            "value": "UTC",
            "description": "System timezone",
            "data_type": "string"
        }
    ]
    
    created_count = 0
    skipped_count = 0
    now = datetime.utcnow()
    
    for default in defaults:
        existing = await col.find_one({"key": default["key"]})
        if not existing:
            default["updated_at"] = now
            await col.insert_one(default)
            created_count += 1
        else:
            skipped_count += 1
    
    return {
        "status": "success",
        "message": "Default settings initialized",
        "data": {
            "created": created_count,
            "skipped": skipped_count
        }
    }


@router.get("/audit-logs")
async def get_settings_audit_logs(
    limit: int = Query(100, ge=1, le=1000),
    skip: int = Query(0, ge=0)
) -> Dict[str, Any]:
    """
    Get audit logs for settings changes.
    """
    audit_col = audit_logs_collection()
    
    filters = {"entity_type": "setting"}
    total = await audit_col.count_documents(filters)
    
    cursor = audit_col.find(filters).sort("timestamp", -1).skip(skip).limit(limit)
    logs = []
    
    async for log in cursor:
        log["_id"] = str(log["_id"])
        log["timestamp"] = log["timestamp"].isoformat() if hasattr(log["timestamp"], "isoformat") else str(log["timestamp"])
        logs.append(log)
    
    return {
        "status": "success",
        "data": {
            "total": total,
            "skip": skip,
            "limit": limit,
            "logs": logs
        }
    }
