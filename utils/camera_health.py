import cv2
import time
import threading
import logging
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple
from pymongo import MongoClient
import os

logger = logging.getLogger(__name__)

# MongoDB connection
MONGO_URI = os.environ.get('MONGO_URI', 'mongodb://localhost:27017')
MONGO_DB = os.environ.get('MONGO_DB', 'face_attendance')

# Health check configuration
HEALTH_CHECK_INTERVAL = 60  # seconds
CONNECTION_TIMEOUT = 10  # seconds
MAX_RETRY_ATTEMPTS = 3
RETRY_DELAY = 2  # seconds
FPS_SAMPLE_FRAMES = 30  # frames to sample for FPS calculation

# Alert thresholds
LATENCY_WARNING_MS = 1000  # 1 second
LATENCY_CRITICAL_MS = 3000  # 3 seconds
FPS_WARNING = 10  # frames per second
CONSECUTIVE_FAILURE_ALERT = 3

# Global state
CAMERA_HEALTH_DATA: Dict[str, dict] = {}
CAMERA_ERROR_COUNTS: Dict[str, int] = {}
CAMERA_CONSECUTIVE_FAILURES: Dict[str, int] = {}
CAMERA_UPTIME_HISTORY: Dict[str, list] = {}

# Import CAMERAS from live_multi router
try:
    from app.routers.live_multi import CAMERAS
    logger.info("Successfully imported CAMERAS registry from live_multi")
except ImportError:
    logger.warning("Could not import CAMERAS from live_multi, using empty registry")
    CAMERAS = {}


def get_mongo_client():
    """Get MongoDB client for health logging"""
    return MongoClient(MONGO_URI)


def log_health_to_db(camera_id: str, health_data: dict):
    """Log camera health data to MongoDB"""
    try:
        client = get_mongo_client()
        db = client[MONGO_DB]
        collection = db['camera_health_logs']
        
        log_entry = {
            "camera_id": camera_id,
            "timestamp": datetime.now(),
            "status": health_data.get("status"),
            "is_accessible": health_data.get("is_accessible"),
            "response_time_ms": health_data.get("response_time_ms"),
            "frame_rate": health_data.get("frame_rate"),
            "error_message": health_data.get("error_message"),
            "consecutive_failures": health_data.get("consecutive_failures", 0)
        }
        
        collection.insert_one(log_entry)
        client.close()
    except Exception as e:
        logger.error(f"Failed to log health data to MongoDB: {e}")


def check_camera_detailed(camera_source, camera_id: str, timeout: int = CONNECTION_TIMEOUT) -> dict:
    """
    Comprehensive camera health check with detailed metrics.
    Returns dict with status, metrics, and error information.
    """
    result = {
        "camera_id": camera_id,
        "camera_source": str(camera_source),
        "is_accessible": False,
        "status": "unknown",
        "response_time_ms": None,
        "frame_rate": None,
        "resolution": None,
        "error_message": None,
        "last_check_time": datetime.now()
    }
    
    cap = None
    try:
        # Measure connection time
        start_time = time.time()
        cap = cv2.VideoCapture(camera_source)
        
        if not cap.isOpened():
            result["error_message"] = "Failed to open camera stream"
            result["status"] = "offline"
            return result
        
        connection_time = (time.time() - start_time) * 1000
        result["response_time_ms"] = round(connection_time, 2)
        
        # Try to read a frame
        frame_start = time.time()
        ret, frame = cap.read()
        
        if not ret or frame is None:
            result["error_message"] = "Failed to read frame from camera"
            result["status"] = "offline"
            return result
        
        # Camera is accessible
        result["is_accessible"] = True
        
        # Get resolution
        height, width = frame.shape[:2]
        result["resolution"] = f"{width}x{height}"
        
        # Calculate FPS (sample multiple frames)
        fps_start = time.time()
        frame_count = 0
        max_frames = min(FPS_SAMPLE_FRAMES, 30)  # Limit sampling time
        
        for _ in range(max_frames):
            ret, _ = cap.read()
            if ret:
                frame_count += 1
            else:
                break
        
        fps_duration = time.time() - fps_start
        if fps_duration > 0 and frame_count > 0:
            result["frame_rate"] = round(frame_count / fps_duration, 2)
        
        # Determine status based on metrics
        if result["response_time_ms"] > LATENCY_CRITICAL_MS:
            result["status"] = "degraded"
            result["error_message"] = f"High latency: {result['response_time_ms']}ms"
        elif result["frame_rate"] and result["frame_rate"] < FPS_WARNING:
            result["status"] = "degraded"
            result["error_message"] = f"Low FPS: {result['frame_rate']}"
        elif result["response_time_ms"] > LATENCY_WARNING_MS:
            result["status"] = "degraded"
            result["error_message"] = f"Elevated latency: {result['response_time_ms']}ms"
        else:
            result["status"] = "online"
        
    except Exception as e:
        result["error_message"] = str(e)
        result["status"] = "offline"
        logger.error(f"Error checking camera {camera_id}: {e}")
    
    finally:
        if cap is not None:
            cap.release()
    
    return result


def check_camera_with_retry(camera_source, camera_id: str) -> dict:
    """
    Check camera with retry logic and exponential backoff.
    """
    for attempt in range(MAX_RETRY_ATTEMPTS):
        result = check_camera_detailed(camera_source, camera_id)
        
        if result["is_accessible"]:
            # Reset consecutive failures on success
            CAMERA_CONSECUTIVE_FAILURES[camera_id] = 0
            return result
        
        if attempt < MAX_RETRY_ATTEMPTS - 1:
            delay = RETRY_DELAY * (2 ** attempt)  # Exponential backoff
            logger.warning(f"Camera {camera_id} check failed, retrying in {delay}s (attempt {attempt + 1}/{MAX_RETRY_ATTEMPTS})")
            time.sleep(delay)
    
    # All retries failed
    CAMERA_CONSECUTIVE_FAILURES[camera_id] = CAMERA_CONSECUTIVE_FAILURES.get(camera_id, 0) + 1
    CAMERA_ERROR_COUNTS[camera_id] = CAMERA_ERROR_COUNTS.get(camera_id, 0) + 1
    
    return result


def calculate_uptime_percentage(camera_id: str, hours: int = 24) -> float:
    """
    Calculate camera uptime percentage over the last N hours.
    """
    try:
        client = get_mongo_client()
        db = client[MONGO_DB]
        collection = db['camera_health_logs']
        
        since = datetime.now() - timedelta(hours=hours)
        
        logs = list(collection.find({
            "camera_id": camera_id,
            "timestamp": {"$gte": since}
        }).sort("timestamp", -1))
        
        client.close()
        
        if not logs:
            return 0.0
        
        online_count = sum(1 for log in logs if log.get("is_accessible", False))
        total_count = len(logs)
        
        return round((online_count / total_count) * 100, 2)
    
    except Exception as e:
        logger.error(f"Error calculating uptime for {camera_id}: {e}")
        return 0.0


def camera_health_monitor():
    """
    Periodically checks all cameras and updates health status.
    Runs in background thread with comprehensive monitoring.
    """
    global CAMERA_HEALTH_DATA
    
    logger.info("Camera health monitor started")
    
    while True:
        try:
            if not CAMERAS:
                logger.debug("No cameras registered, skipping health check")
                time.sleep(HEALTH_CHECK_INTERVAL)
                continue
            
            for cam_id, cam_src in CAMERAS.items():
                logger.debug(f"Checking health for camera: {cam_id}")
                
                # Perform health check with retry
                health_data = check_camera_with_retry(cam_src, cam_id)
                
                # Calculate uptime
                uptime = calculate_uptime_percentage(cam_id, hours=24)
                health_data["uptime_percentage"] = uptime
                health_data["error_count"] = CAMERA_ERROR_COUNTS.get(cam_id, 0)
                health_data["consecutive_failures"] = CAMERA_CONSECUTIVE_FAILURES.get(cam_id, 0)
                
                # Store in global state
                CAMERA_HEALTH_DATA[cam_id] = health_data
                
                # Log to database
                log_health_to_db(cam_id, health_data)
                
                # Check for alerts
                if health_data["consecutive_failures"] >= CONSECUTIVE_FAILURE_ALERT:
                    logger.warning(f"ALERT: Camera {cam_id} has {health_data['consecutive_failures']} consecutive failures")
                
                logger.info(f"Camera {cam_id}: {health_data['status']} (uptime: {uptime}%)")
            
        except Exception as e:
            logger.error(f"Error in health monitor loop: {e}")
        
        time.sleep(HEALTH_CHECK_INTERVAL)


def start_camera_health_monitor():
    """Start the camera health monitoring thread"""
    t = threading.Thread(target=camera_health_monitor, daemon=True)
    t.start()
    logger.info("Camera health monitor thread started")


def get_camera_health(camera_id: Optional[str] = None) -> dict:
    """
    Get current health status for all cameras or a specific camera.
    """
    if camera_id:
        return CAMERA_HEALTH_DATA.get(camera_id, {
            "camera_id": camera_id,
            "status": "unknown",
            "error_message": "No health data available"
        })
    
    return CAMERA_HEALTH_DATA


def get_camera_health_history(camera_id: str, hours: int = 24) -> list:
    """
    Get historical health data for a camera from MongoDB.
    """
    try:
        client = get_mongo_client()
        db = client[MONGO_DB]
        collection = db['camera_health_logs']
        
        since = datetime.now() - timedelta(hours=hours)
        
        logs = list(collection.find({
            "camera_id": camera_id,
            "timestamp": {"$gte": since}
        }).sort("timestamp", -1).limit(1000))
        
        client.close()
        
        # Convert ObjectId to string for JSON serialization
        for log in logs:
            log['_id'] = str(log['_id'])
            log['timestamp'] = log['timestamp'].isoformat()
        
        return logs
    
    except Exception as e:
        logger.error(f"Error fetching health history for {camera_id}: {e}")
        return []


def get_camera_alerts() -> list:
    """
    Get list of cameras with current issues/alerts.
    """
    alerts = []
    
    for cam_id, health_data in CAMERA_HEALTH_DATA.items():
        if health_data.get("status") == "offline":
            alerts.append({
                "camera_id": cam_id,
                "alert_type": "offline",
                "severity": "critical",
                "message": f"Camera is offline: {health_data.get('error_message', 'Unknown error')}",
                "timestamp": health_data.get("last_check_time"),
                "consecutive_failures": health_data.get("consecutive_failures", 0)
            })
        elif health_data.get("status") == "degraded":
            severity = "critical" if health_data.get("response_time_ms", 0) > LATENCY_CRITICAL_MS else "warning"
            alerts.append({
                "camera_id": cam_id,
                "alert_type": "degraded",
                "severity": severity,
                "message": health_data.get("error_message", "Camera performance degraded"),
                "timestamp": health_data.get("last_check_time"),
                "consecutive_failures": health_data.get("consecutive_failures", 0)
            })
    
    return alerts


def get_health_statistics() -> dict:
    """
    Get aggregate statistics for all cameras.
    """
    total = len(CAMERA_HEALTH_DATA)
    online = sum(1 for h in CAMERA_HEALTH_DATA.values() if h.get("status") == "online")
    offline = sum(1 for h in CAMERA_HEALTH_DATA.values() if h.get("status") == "offline")
    degraded = sum(1 for h in CAMERA_HEALTH_DATA.values() if h.get("status") == "degraded")
    
    uptimes = [h.get("uptime_percentage", 0) for h in CAMERA_HEALTH_DATA.values()]
    avg_uptime = round(sum(uptimes) / len(uptimes), 2) if uptimes else 0.0
    
    cameras_with_issues = [
        cam_id for cam_id, h in CAMERA_HEALTH_DATA.items()
        if h.get("status") in ["offline", "degraded"]
    ]
    
    return {
        "total_cameras": total,
        "online_cameras": online,
        "offline_cameras": offline,
        "degraded_cameras": degraded,
        "average_uptime": avg_uptime,
        "cameras_with_issues": cameras_with_issues
    }
