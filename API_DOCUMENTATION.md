# Face Recognition Attendance System - API Documentation

## Overview
Complete REST API for face recognition-based attendance management system with MongoDB backend, comprehensive analytics, and report generation capabilities.

## Base URL
```
http://localhost:8000
```

## API Endpoints

### 1. Dashboard API (`/dashboard`)

#### Get Dashboard Statistics
```
GET /dashboard/statistics
```
**Description:** Get comprehensive dashboard statistics including attendance summary, employee stats, and attendance analytics.

**Response:**
```json
{
  "status": "success",
  "data": {
    "summary": {
      "total_employees": 50,
      "active_employees": 48,
      "on_leave": 2,
      "unknown_faces_rejected": 5
    },
    "today": {
      "date": "2024-01-15",
      "present": 45,
      "absent": 3,
      "late": 8,
      "on_time": 37,
      "attendance_percentage": 90.0
    },
    "weekly": {
      "start_date": "2024-01-15",
      "end_date": "2024-01-21",
      "present": 220,
      "absent": 30
    },
    "monthly": {
      "year": 2024,
      "month": 1,
      "present": 900,
      "absent": 100,
      "attendance_percentage": 90.0
    },
    "recent_activity": [
      {
        "employee_id": "EMP001",
        "employee_name": "John Doe",
        "timestamp": "2024-01-15T09:15:30",
        "status": "check-in"
      }
    ]
  }
}
```

#### Get Attendance Analytics
```
GET /dashboard/analytics?days=30
```
**Parameters:**
- `days` (int, 1-365): Number of days to analyze (default: 30)

**Response:** Daily statistics, top attendees, and frequent absentees


### 2. Attendance History API (`/attendance-history`)

#### Get Filtered Attendance History
```
GET /attendance-history/?employee_id=EMP001&start_date=2024-01-01&end_date=2024-01-31&status=check-in&limit=100&skip=0
```
**Parameters:**
- `employee_id` (optional): Filter by specific employee
- `start_date` (optional): ISO format date (2024-01-01)
- `end_date` (optional): ISO format date (2024-01-31)
- `status` (optional): "check-in" or "check-out"
- `limit` (int, 1-1000): Records per page (default: 100)
- `skip` (int, >= 0): Records to skip (default: 0)

#### Get Daily Summary
```
GET /attendance-history/daily-summary/2024-01-15
```
**Response:**
```json
{
  "status": "success",
  "data": {
    "date": "2024-01-15",
    "summary": {
      "total_employees": 50,
      "present": 45,
      "absent": 5,
      "attendance_percentage": 90.0,
      "late_arrivals": 8
    },
    "attendance": [
      {
        "employee_id": "EMP001",
        "employee_name": "John Doe",
        "check_in": "2024-01-15T09:15:30",
        "check_out": "2024-01-15T17:30:45",
        "status": "present",
        "duration_hours": 8.25
      }
    ],
    "late_arrivals": [
      {
        "employee_id": "EMP002",
        "employee_name": "Jane Smith",
        "shift_start": "09:00",
        "actual_checkin": "2024-01-15T09:15:30",
        "minutes_late": 15
      }
    ]
  }
}
```

#### Get Employee Attendance History
```
GET /attendance-history/employee/EMP001?start_date=2024-01-01&end_date=2024-01-31&limit=100&skip=0
```

#### Add Manual Attendance Entry
```
POST /attendance-history/manual-entry?employee_id=EMP001&timestamp_str=2024-01-15T09:00:00&status=check-in&notes=Manual entry
```


### 3. Unknown Faces API (`/unknown-faces`)

#### List Unknown Faces
```
GET /unknown-faces/?processed=false&limit=100&skip=0
```
**Parameters:**
- `processed` (optional): Filter by processing status
- `limit` (int): Records per page
- `skip` (int): Records to skip

#### Get Unknown Face Details
```
GET /unknown-faces/{rejection_id}
```

#### Update Unknown Face
```
PUT /unknown-faces/{rejection_id}
Content-Type: application/json

{
  "notes": "Suspicious person",
  "marked_as_processed": true
}
```

#### Assign Unknown Face to Employee
```
POST /unknown-faces/{rejection_id}/assign-employee?employee_id=EMP001
```
**Description:** Identify an unknown face as a known employee

#### Delete Unknown Face
```
DELETE /unknown-faces/{rejection_id}
```

#### Upload Unknown Face Image
```
POST /unknown-faces/upload
Content-Type: multipart/form-data

file: <image file>
notes: "Uploaded for manual review"
```

#### Get Unknown Faces Summary
```
GET /unknown-faces/stats/summary
```
**Response:**
```json
{
  "status": "success",
  "data": {
    "total_unknown_faces": 25,
    "unprocessed": 10,
    "processed": 15,
    "average_confidence": 0.4523,
    "recent_unknown_faces": [...]
  }
}
```


### 4. Reports API (`/reports`)

#### Export Daily Report
```
GET /reports/daily/2024-01-15?format=json
```
**Query Parameters:**
- `format` (string): "json" | "excel" | "pdf" (default: json)

**Response:** Daily attendance report with present/absent status for each employee

#### Export Attendance Range Report
```
GET /reports/range?start_date=2024-01-01&end_date=2024-01-31&format=excel
```
**Query Parameters:**
- `start_date` (required): ISO format date
- `end_date` (required): ISO format date
- `employee_id` (optional): Filter by specific employee
- `format` (string): "json" | "excel" | "pdf" (default: json)

#### Export Monthly Report
```
GET /reports/monthly/2024/01?format=pdf
```
**Path Parameters:**
- `year` (int): Year (e.g., 2024)
- `month` (int): Month (1-12)

**Query Parameters:**
- `format` (string): "json" | "excel" | "pdf"

**Note:** Excel and PDF exports require openpyxl and reportlab packages installed


### 5. Employee API (`/employees`)

#### List All Employees
```
GET /employees/
```

#### Get Employee Details
```
GET /employees/{employee_id}
```

#### Get Employee Profile with Statistics
```
GET /employees/profile/{employee_id}?days=30
```
**Response:** Detailed profile including attendance summary for the specified period

**Response:**
```json
{
  "status": "success",
  "data": {
    "profile": {
      "employee_id": "EMP001",
      "name": "John Doe",
      "role": "Software Engineer",
      "department": "Engineering",
      "email": "john@company.com",
      "phone": "1234567890",
      "employment_status": "active",
      "shift_start": "09:00",
      "shift_end": "17:00"
    },
    "attendance_summary": {
      "period_days": 30,
      "days_present": 28,
      "check_ins": 28,
      "check_outs": 28,
      "attendance_percentage": 93.33
    },
    "today": {
      "status": "present",
      "check_in_time": "2024-01-15T09:10:30",
      "check_out_time": null
    },
    "recent_attendance": [...]
  }
}
```

#### Create Employee
```
POST /employees/
Content-Type: application/json

{
  "employee_id": "EMP001",
  "name": "John Doe",
  "role": "Software Engineer",
  "department": "Engineering",
  "employment_status": "active",
  "leave_status": "none",
  "shift_start": "09:00",
  "shift_end": "17:00",
  "email": "john@company.com",
  "phone": "1234567890",
  "embedding": null
}
```

#### Update Employee
```
PUT /employees/{employee_id}
Content-Type: application/json

{
  "name": "John Doe Updated",
  "role": "Senior Engineer",
  "leave_status": "sick_leave"
}
```

#### Delete Employee
```
DELETE /employees/{employee_id}
```


### 6. Attendance API (`/attendance`)

#### Check-in
```
POST /attendance/login
Content-Type: application/json

{
  "employee_id": "EMP001",
  "employee_name": "John Doe",
  "notes": ""
}
```

#### Check-out
```
POST /attendance/logout
Content-Type: application/json

{
  "employee_id": "EMP001",
  "employee_name": "John Doe",
  "notes": ""
}
```

#### Log Attendance (Auto-detect check-in/out)
```
POST /attendance/log
Content-Type: application/json

{
  "employee_id": "EMP001",
  "employee_name": "John Doe",
  "notes": "Face recognized"
}
```

#### Get Recent Records
```
GET /attendance/recent?limit=50
```


### 7. Face Recognition API (`/recognize`)

#### Recognize Face from Image
```
POST /recognize/image
Content-Type: multipart/form-data

file: <image file>
threshold: 0.6
```
**Response:**
```json
{
  "faces": [
    {
      "employee_id": "EMP001",
      "name": "John Doe",
      "distance": 0.45
    }
  ]
}
```


### 8. Embeddings API (`/embeddings`)

#### Upload Face Embedding
```
POST /embeddings/upload
Content-Type: application/json

{
  "employee_id": "EMP001",
  "embedding": [0.123, 0.456, ..., 0.789]
}
```

#### List All Embeddings
```
GET /embeddings/list
```


### 9. Settings API (`/settings`)

#### List All Settings
```
GET /settings/
```

#### Get Specific Setting
```
GET /settings/{key}
```
**Example:**
```
GET /settings/recognition_confidence_threshold
```

#### Create/Update Setting
```
POST /settings/{key}
Content-Type: application/json

{
  "value": 0.65,
  "description": "Minimum confidence for face recognition"
}
```

#### Delete Setting
```
DELETE /settings/{key}
```

#### Initialize Default Settings
```
POST /settings/initialize-defaults
```
**Description:** Create system with default settings (run once on first setup)

**Default Settings:**
- `default_shift_start`: "09:00"
- `default_shift_end`: "17:00"
- `recognition_confidence_threshold`: 0.6
- `duplicate_check_interval_seconds`: 30
- `notifications_enabled`: true
- `late_grace_minutes`: 10
- `system_name`: "Face Attendance System"
- `system_timezone`: "UTC"

#### Get Settings Audit Logs
```
GET /settings/audit-logs?limit=100&skip=0
```


### 10. Camera Health API (`/camera-health`)

#### Check Camera Health
```
POST /camera-health/check
Content-Type: application/json

{
  "camera_id": "CAM001",
  "camera_source": "rtsp://192.168.1.100/stream"
}
```

#### Get Camera Status
```
GET /camera-health/status/{camera_id}
```

#### Get All Camera Status
```
GET /camera-health/all
```


## MongoDB Collections

### employees
```json
{
  "_id": ObjectId,
  "employee_id": "EMP001",
  "name": "John Doe",
  "role": "Software Engineer",
  "department": "Engineering",
  "employment_status": "active",
  "leave_status": "none",
  "shift_start": "09:00",
  "shift_end": "17:00",
  "email": "john@company.com",
  "phone": "1234567890",
  "embedding": [...],
  "created_at": "2024-01-01T10:00:00",
  "updated_at": "2024-01-15T10:00:00"
}
```

### attendance
```json
{
  "_id": ObjectId,
  "employee_id": "EMP001",
  "employee_name": "John Doe",
  "timestamp": "2024-01-15T09:15:30",
  "status": "check-in",
  "confidence": 0.95,
  "notes": "Face recognized"
}
```

### face_rejections
```json
{
  "_id": ObjectId,
  "employee_id": null,
  "timestamp": "2024-01-15T09:15:30",
  "confidence": 0.45,
  "image_path": "unknown_faces/...",
  "notes": "Unknown person",
  "marked_as_processed": false
}
```

### system_settings
```json
{
  "_id": ObjectId,
  "key": "recognition_confidence_threshold",
  "value": 0.6,
  "description": "Minimum confidence for face recognition",
  "data_type": "number",
  "updated_at": "2024-01-15T10:00:00"
}
```

### audit_logs
```json
{
  "_id": ObjectId,
  "action": "create/update/delete",
  "entity_type": "employee/setting/attendance",
  "entity_id": "EMP001",
  "user_id": "admin",
  "changes": {...},
  "timestamp": "2024-01-15T10:00:00"
}
```


## Response Format

All API responses follow a standard format:

**Success Response (2xx):**
```json
{
  "status": "success",
  "message": "Optional message",
  "data": {...}
}
```

**Error Response (4xx/5xx):**
```json
{
  "detail": "Error message"
}
```


## Status Codes

- `200 OK`: Success
- `201 Created`: Resource created
- `400 Bad Request`: Invalid input
- `404 Not Found`: Resource not found
- `500 Internal Server Error`: Server error


## Common Filters

### Date Filters
- Use ISO format: `2024-01-15` or `2024-01-15T09:00:00`
- Supports range queries with `start_date` and `end_date`

### Pagination
- All list endpoints support `limit` and `skip` parameters
- Maximum limit is typically 1000

### Status Filters
- Attendance: "check-in", "check-out"
- Employment: "active", "probation", "terminated"
- Leave: "none", "sick_leave", "vacation", "maternity"


## Error Handling

The API uses HTTP status codes and standard error messages:

```json
{
  "detail": "Employee not found"
}
```

Common errors:
- `404 Not Found`: Resource doesn't exist
- `400 Bad Request`: Invalid parameters or data
- `409 Conflict`: Resource already exists
- `500 Internal Server Error`: Server error


## Authentication Note

The current implementation doesn't include authentication. For production use, implement:
- JWT-based authentication
- Role-based access control (RBAC)
- API key management
- Request signing


## Environment Variables

Set these in `.env` file:

```
MONGO_URI=mongodb://localhost:27017
MONGO_DB=face_attendance
EMPLOYEES_COLLECTION=employees
ATTENDANCE_COLLECTION=attendance
FACE_REJECTIONS_COLLECTION=face_rejections
EMBEDDINGS_METADATA_COLLECTION=embeddings_metadata
SYSTEM_SETTINGS_COLLECTION=system_settings
AUDIT_LOGS_COLLECTION=audit_logs
LATE_GRACE_MINUTES=10
DUPLICATE_INTERVAL_SECONDS=30
```


## Setup Instructions

1. **Install dependencies:**
```bash
pip install -r requirements.txt
```

2. **Initialize system settings:**
```bash
curl -X POST http://localhost:8000/settings/initialize-defaults
```

3. **Start the server:**
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

4. **Access API documentation:**
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc


## Example React Dashboard Integration

```javascript
// Get dashboard statistics
const response = await fetch('/dashboard/statistics');
const data = await response.json();

// Get employee profile
const profile = await fetch('/employees/profile/EMP001?days=30');
const profileData = await profile.json();

// Export report
const excel = await fetch('/reports/monthly/2024/01?format=excel');
const blob = await excel.blob();

// Get attendance history with filters
const history = await fetch(
  '/attendance-history/?employee_id=EMP001&start_date=2024-01-01&end_date=2024-01-31'
);
```


## Rate Limiting

Not implemented yet. For production, consider:
- Per-IP rate limiting
- Per-user rate limiting
- Throttling for bulk operations


## Caching

Consider caching for:
- `/dashboard/statistics`: 5 minutes
- `/employees/`: 10 minutes
- Employee profiles: 5 minutes
- Settings: 30 minutes


## Testing

Use Postman or similar tools with provided examples. Interactive docs available at:
- http://localhost:8000/docs (Swagger UI)
- http://localhost:8000/redoc (ReDoc)
