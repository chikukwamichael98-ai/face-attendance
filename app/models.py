from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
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
    email: Optional[str] = None
    phone: Optional[str] = None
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


# Unknown Face / Face Rejection Models
class FaceRejection(BaseModel):
    employee_id: Optional[str] = None
    timestamp: datetime
    confidence: float
    image_path: Optional[str] = None
    notes: Optional[str] = None
    marked_as_processed: bool = False


class FaceRejectionUpdate(BaseModel):
    notes: Optional[str] = None
    marked_as_processed: Optional[bool] = None


# Attendance History Models
class AttendanceHistoryQuery(BaseModel):
    employee_id: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    status: Optional[str] = None  # "check-in", "check-out"
    limit: int = 100
    skip: int = 0


# Analytics Models
class DailyStats(BaseModel):
    date: str
    present: int
    absent: int
    late: int
    on_time: int
    total_employees: int


class AttendanceAnalytics(BaseModel):
    total_employees: int
    present_today: int
    absent_today: int
    on_leave_today: int
    late_today: int
    on_time_today: int
    attendance_percentage: float
    weekly_present: int
    weekly_absent: int
    monthly_present: int
    monthly_absent: int
    monthly_attendance_percentage: float


# System Settings Models
class SystemSettings(BaseModel):
    key: str
    value: Any
    description: Optional[str] = None
    data_type: str = "string"  # string, number, boolean, json
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class SystemSettingsUpdate(BaseModel):
    value: Any
    description: Optional[str] = None


# Audit Log Models
class AuditLog(BaseModel):
    action: str  # create, update, delete, login, logout, unknown_face, etc.
    entity_type: str  # employee, attendance, settings, etc.
    entity_id: Optional[str] = None
    user_id: Optional[str] = None
    changes: Optional[dict] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    ip_address: Optional[str] = None
    details: Optional[str] = None


# Dashboard Models
class DashboardStats(BaseModel):
    summary: Dict[str, Any]
    today_attendance: Dict[str, Any]
    recent_activity: List[Dict[str, Any]]
    alerts: List[Dict[str, Any]]
    employee_stats: Dict[str, Any]
