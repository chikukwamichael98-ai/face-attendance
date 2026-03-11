from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from app.models import (
    CameraHealthMetrics, 
    CameraHealthStats, 
    CameraAlert,
    CameraHealthHistory
)
from utils.camera_health import (
    get_camera_health,
    get_camera_health_history,
    get_camera_alerts,
    get_health_statistics,
    start_camera_health_monitor,
    check_camera_with_retry,
    CAMERAS
)
from datetime import datetime

router = APIRouter(prefix="/camera-health", tags=["Camera Health Monitoring"])

# Start the camera health monitor thread on import
start_camera_health_monitor()


@router.get("/", response_model=dict)
def get_all_cameras_health():
    """
    Get current health status of all registered cameras.
    
    Returns comprehensive health metrics including:
    - Connection status (online/offline/degraded)
    - Response time and latency
    - Frame rate (FPS)
    - Resolution
    - Uptime percentage (24h)
    - Error counts and messages
    """
    health_data = get_camera_health()
    
    if not health_data:
        return {
            "message": "No cameras registered or no health data available",
            "cameras": {}
        }
    
    return {
        "timestamp": datetime.now().isoformat(),
        "total_cameras": len(health_data),
        "cameras": health_data
    }


@router.get("/{camera_id}", response_model=dict)
def get_camera_health_detail(camera_id: str):
    """
    Get detailed health information for a specific camera.
    
    Parameters:
    - camera_id: The unique identifier of the camera
    
    Returns detailed metrics including connection status, performance metrics,
    and error information.
    """
    health_data = get_camera_health(camera_id)
    
    if not health_data or health_data.get("status") == "unknown":
        raise HTTPException(
            status_code=404,
            detail=f"Camera '{camera_id}' not found or no health data available"
        )
    
    return {
        "camera_id": camera_id,
        "health_data": health_data,
        "timestamp": datetime.now().isoformat()
    }


@router.get("/{camera_id}/history", response_model=dict)
def get_camera_history(
    camera_id: str,
    hours: int = Query(default=24, ge=1, le=168, description="Number of hours of history to retrieve (1-168)")
):
    """
    Get historical health data for a specific camera.
    
    Parameters:
    - camera_id: The unique identifier of the camera
    - hours: Number of hours of history to retrieve (default: 24, max: 168/7 days)
    
    Returns a list of historical health check records from MongoDB.
    """
    if camera_id not in CAMERAS:
        raise HTTPException(
            status_code=404,
            detail=f"Camera '{camera_id}' not found in registry"
        )
    
    history = get_camera_health_history(camera_id, hours)
    
    return {
        "camera_id": camera_id,
        "hours_requested": hours,
        "record_count": len(history),
        "history": history
    }


@router.post("/{camera_id}/test", response_model=dict)
def manual_health_check(camera_id: str):
    """
    Manually trigger a health check for a specific camera.
    
    This performs an immediate health check outside of the regular monitoring cycle.
    Useful for troubleshooting or verifying camera status after configuration changes.
    
    Parameters:
    - camera_id: The unique identifier of the camera
    """
    if camera_id not in CAMERAS:
        raise HTTPException(
            status_code=404,
            detail=f"Camera '{camera_id}' not found in registry"
        )
    
    camera_source = CAMERAS[camera_id]
    
    # Perform immediate health check
    health_result = check_camera_with_retry(camera_source, camera_id)
    
    return {
        "camera_id": camera_id,
        "test_timestamp": datetime.now().isoformat(),
        "result": health_result,
        "message": f"Manual health check completed for camera '{camera_id}'"
    }


@router.get("/alerts/active", response_model=dict)
def get_active_alerts():
    """
    Get list of cameras with current issues or alerts.
    
    Returns cameras that are:
    - Offline (critical)
    - Degraded performance (warning/critical)
    - High latency
    - Low frame rate
    
    Includes severity levels and consecutive failure counts.
    """
    alerts = get_camera_alerts()
    
    critical_alerts = [a for a in alerts if a.get("severity") == "critical"]
    warning_alerts = [a for a in alerts if a.get("severity") == "warning"]
    
    return {
        "timestamp": datetime.now().isoformat(),
        "total_alerts": len(alerts),
        "critical_count": len(critical_alerts),
        "warning_count": len(warning_alerts),
        "alerts": alerts
    }


@router.get("/stats/summary", response_model=CameraHealthStats)
def get_health_summary():
    """
    Get aggregate statistics and summary for all cameras.
    
    Returns:
    - Total number of cameras
    - Count by status (online/offline/degraded)
    - Average uptime percentage
    - List of cameras with issues
    """
    stats = get_health_statistics()
    return stats


@router.get("/stats/uptime", response_model=dict)
def get_uptime_report(
    hours: int = Query(default=24, ge=1, le=168, description="Time period for uptime calculation")
):
    """
    Get uptime report for all cameras over a specified time period.
    
    Parameters:
    - hours: Time period in hours (default: 24, max: 168/7 days)
    
    Returns uptime percentage for each camera.
    """
    from utils.camera_health import calculate_uptime_percentage
    
    health_data = get_camera_health()
    
    uptime_report = {}
    for camera_id in health_data.keys():
        uptime = calculate_uptime_percentage(camera_id, hours)
        uptime_report[camera_id] = {
            "uptime_percentage": uptime,
            "period_hours": hours
        }
    
    # Calculate overall average
    uptimes = [data["uptime_percentage"] for data in uptime_report.values()]
    avg_uptime = round(sum(uptimes) / len(uptimes), 2) if uptimes else 0.0
    
    return {
        "period_hours": hours,
        "average_uptime": avg_uptime,
        "cameras": uptime_report,
        "timestamp": datetime.now().isoformat()
    }
