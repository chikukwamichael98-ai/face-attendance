from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class Employee(BaseModel):
    id: str = Field(..., alias='_id')
    name: str
    metadata: Optional[dict] = None


class EmployeeCreate(BaseModel):
    employee_id: str
    name: str
    role: str
    department: str
    employment_status: str = "active"
    leave_status: str = "none"
    shift_start: str = "09:00"
    shift_end: str = "17:00"
    email: str
    phone: str
    embedding: Optional[List[float]] = None


class EmployeeUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None
    department: Optional[str] = None
    employment_status: Optional[str] = None
    leave_status: Optional[str] = None
    shift_start: Optional[str] = None
    shift_end: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    embedding: Optional[List[float]] = None


class EmbeddingIn(BaseModel):
    employee_id: str
    embedding: List[float]


class AttendanceRecord(BaseModel):
    employee_id: str
    employee_name: str
    timestamp: datetime
    confidence: float


class AttendanceLogIn(BaseModel):
    employee_id: str
    employee_name: Optional[str] = None
    notes: Optional[str] = None


# Camera Health Models
class CameraHealthMetrics(BaseModel):
    """Detailed health metrics for a camera"""
    camera_id: str
    camera_source: str
    status: str  # "online", "offline", "degraded", "unknown"
    is_accessible: bool
    last_check_time: datetime
    response_time_ms: Optional[float] = None
    frame_rate: Optional[float] = None
    resolution: Optional[str] = None
    error_message: Optional[str] = None
    error_count: int = 0
    uptime_percentage: Optional[float] = None
    consecutive_failures: int = 0


class CameraHealthHistory(BaseModel):
    """Historical health record for MongoDB"""
    camera_id: str
    timestamp: datetime
    status: str
    is_accessible: bool
    response_time_ms: Optional[float] = None
    error_message: Optional[str] = None


class CameraHealthStats(BaseModel):
    """Aggregate statistics for camera health"""
    total_cameras: int
    online_cameras: int
    offline_cameras: int
    degraded_cameras: int
    average_uptime: float
    cameras_with_issues: List[str]


class CameraAlert(BaseModel):
    """Alert information for problematic cameras"""
    camera_id: str
    alert_type: str  # "offline", "degraded", "high_latency", "low_fps"
    severity: str  # "critical", "warning", "info"
    message: str
    timestamp: datetime
    consecutive_failures: int
