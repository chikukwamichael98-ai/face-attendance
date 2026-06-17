# Quick Start Guide - Face Attendance API

## 🚀 Installation & Setup

### Step 1: Install Dependencies
```bash
cd face-attendance
pip install -r requirements.txt
```

### Step 2: Configure Environment
Create `.env` file:
```
MONGO_URI=mongodb://localhost:27017
MONGO_DB=face_attendance
LATE_GRACE_MINUTES=10
DUPLICATE_INTERVAL_SECONDS=30
```

### Step 3: Start Server
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Step 4: Initialize System
```bash
curl -X POST http://localhost:8000/settings/initialize-defaults
```

## 📚 Core API Endpoints

### Dashboard & Analytics
```
GET /dashboard/statistics          # Overall system status
GET /dashboard/analytics?days=30   # Detailed trends
```

### Employee Management
```
GET /employees/                    # List employees
GET /employees/{emp_id}            # Get employee
GET /employees/profile/{emp_id}    # Profile with stats
POST /employees/                   # Create employee
PUT /employees/{emp_id}            # Update employee
DELETE /employees/{emp_id}         # Delete employee
```

### Attendance Tracking
```
GET /attendance-history/           # Filter attendance
GET /attendance-history/daily-summary/{date}  # Daily report
GET /attendance-history/employee/{emp_id}    # Employee history
POST /attendance/login             # Check-in
POST /attendance/logout            # Check-out
POST /attendance/log               # Auto log
```

### Unknown Faces
```
GET /unknown-faces/                # List unknown
GET /unknown-faces/{id}            # Details
PUT /unknown-faces/{id}            # Update
POST /unknown-faces/{id}/assign-employee  # Assign
DELETE /unknown-faces/{id}         # Delete
```

### Reports & Export
```
GET /reports/daily/{date}?format=json|excel|pdf
GET /reports/range?start_date=...&end_date=...&format=...
GET /reports/monthly/{year}/{month}?format=...
```

### System Settings
```
GET /settings/                     # All settings
GET /settings/{key}                # Get setting
POST /settings/{key}               # Create/update
DELETE /settings/{key}             # Delete
POST /settings/initialize-defaults # Initialize
```

## 📊 Common Use Cases

### Get Today's Attendance
```bash
curl http://localhost:8000/dashboard/statistics
# Returns: present, absent, late, on_time counts
```

### Create New Employee
```bash
curl -X POST http://localhost:8000/employees/ \
  -H "Content-Type: application/json" \
  -d '{
    "employee_id": "EMP001",
    "name": "John Doe",
    "role": "Engineer",
    "department": "IT",
    "email": "john@company.com",
    "phone": "123-456-7890",
    "shift_start": "09:00",
    "shift_end": "17:00"
  }'
```

### Record Check-in
```bash
curl -X POST http://localhost:8000/attendance/log \
  -H "Content-Type: application/json" \
  -d '{
    "employee_id": "EMP001",
    "employee_name": "John Doe"
  }'
```

### Get Employee Profile
```bash
curl http://localhost:8000/employees/profile/EMP001?days=30
# Returns: profile info + attendance stats for 30 days
```

### Export Daily Report
```bash
# JSON
curl http://localhost:8000/reports/daily/2024-01-15?format=json

# Excel
curl http://localhost:8000/reports/daily/2024-01-15?format=excel -o report.xlsx

# PDF
curl http://localhost:8000/reports/daily/2024-01-15?format=pdf -o report.pdf
```

### Filter Attendance History
```bash
curl "http://localhost:8000/attendance-history/?employee_id=EMP001&start_date=2024-01-01&end_date=2024-01-31&status=check-in&limit=50"
```

### Get Unknown Faces
```bash
curl http://localhost:8000/unknown-faces/?processed=false&limit=50
```

### Update System Settings
```bash
curl -X POST http://localhost:8000/settings/recognition_confidence_threshold \
  -H "Content-Type: application/json" \
  -d '{
    "value": 0.65,
    "description": "Updated confidence threshold"
  }'
```

## 🔍 Filter Query Examples

### By Employee
```
?employee_id=EMP001
```

### By Date Range
```
?start_date=2024-01-01&end_date=2024-01-31
```

### By Status
```
?status=check-in
?status=check-out
```

### Pagination
```
?limit=50&skip=0
?limit=100&skip=50
```

### Combined Filters
```
?employee_id=EMP001&start_date=2024-01-01&status=check-in&limit=50
```

## 📈 Analytics Examples

### Get Monthly Analytics
```bash
curl http://localhost:8000/dashboard/analytics?days=30
# Returns:
# - Daily stats for 30 days
# - Top 10 attendees
# - Frequent absentees
# - Best/worst days
# - Trends
```

### Get Employee Statistics
```bash
curl http://localhost:8000/employees/profile/EMP001?days=30
# Returns:
# - Profile info
# - Days present: 28
# - Attendance %: 93.33%
# - Today's status
# - Recent attendance
```

### Get Daily Summary
```bash
curl http://localhost:8000/attendance-history/daily-summary/2024-01-15
# Returns:
# - Present/absent counts
# - Attendance %
# - Late arrivals
# - Duration for each employee
```

## 📄 Report Examples

### Daily Report (All Formats)
```bash
# JSON
curl http://localhost:8000/reports/daily/2024-01-15

# Excel spreadsheet
curl http://localhost:8000/reports/daily/2024-01-15?format=excel -o daily.xlsx

# PDF document
curl http://localhost:8000/reports/daily/2024-01-15?format=pdf -o daily.pdf
```

### Date Range Report
```bash
curl "http://localhost:8000/reports/range?start_date=2024-01-01&end_date=2024-01-31&format=excel" \
  -o monthly_range.xlsx
```

### Specific Employee Report
```bash
curl "http://localhost:8000/reports/range?start_date=2024-01-01&end_date=2024-01-31&employee_id=EMP001&format=excel" \
  -o employee_report.xlsx
```

### Monthly Report
```bash
# JSON
curl http://localhost:8000/reports/monthly/2024/01

# Excel
curl http://localhost:8000/reports/monthly/2024/01?format=excel -o 2024_01.xlsx

# PDF
curl http://localhost:8000/reports/monthly/2024/01?format=pdf -o 2024_01.pdf
```

## 🔧 Configuration

### Default Settings
```
default_shift_start: "09:00"
default_shift_end: "17:00"
recognition_confidence_threshold: 0.6
duplicate_check_interval_seconds: 30
notifications_enabled: true
late_grace_minutes: 10
system_name: "Face Attendance System"
system_timezone: "UTC"
```

### Update Settings
```bash
# Update confidence threshold
curl -X POST http://localhost:8000/settings/recognition_confidence_threshold \
  -H "Content-Type: application/json" \
  -d '{"value": 0.65, "description": "Updated"}'

# Update shift time
curl -X POST http://localhost:8000/settings/default_shift_start \
  -H "Content-Type: application/json" \
  -d '{"value": "08:30", "description": "New shift start"}'

# Get setting
curl http://localhost:8000/settings/recognition_confidence_threshold
```

## 📱 API Documentation

**Interactive Documentation:**
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

**Full Documentation:**
- See `API_DOCUMENTATION.md` for complete reference
- See `IMPLEMENTATION_COMPLETE.md` for implementation details

## 🗂️ Database Collections

| Collection | Purpose |
|-----------|---------|
| `employees` | Employee master data |
| `attendance` | Check-in/check-out logs |
| `face_rejections` | Unrecognized faces |
| `embeddings_metadata` | Face embedding info |
| `system_settings` | System configuration |
| `audit_logs` | Change audit trail |

## 🐛 Debugging

### Check API Status
```bash
curl http://localhost:8000/
# Returns: {"ok": true}
```

### View Swagger Docs
```
http://localhost:8000/docs
```

### Check MongoDB Connection
```bash
# In Python
from app.db import get_db
db = get_db()
print(db.command("ping"))
```

### View Recent Attendance
```bash
curl http://localhost:8000/attendance/recent?limit=10
```

## 🚨 Error Handling

### Common Errors

**404 Not Found**
```json
{"detail": "Employee not found"}
```

**400 Bad Request**
```json
{"detail": "Invalid date format"}
```

**409 Conflict**
```json
{"detail": "Employee ID already exists"}
```

## 💡 Tips

1. **Performance**: Limit results with `limit` and `skip` parameters
2. **Sorting**: Results are sorted by timestamp descending
3. **Dates**: Always use ISO format (2024-01-15)
4. **Filtering**: Combine multiple filters for precise queries
5. **Export**: Use Excel format for large datasets
6. **Pagination**: Use `skip=50&limit=50` for page 2, etc.

## 🔐 Security Notes

Current implementation is for **development only**. For production:

- [ ] Add authentication (JWT)
- [ ] Implement RBAC
- [ ] Use HTTPS
- [ ] Add rate limiting
- [ ] Validate all inputs
- [ ] Secure MongoDB connection
- [ ] Enable audit logging
- [ ] Add request logging

## 📞 Support

Check the following for help:
1. `API_DOCUMENTATION.md` - Complete API reference
2. `IMPLEMENTATION_COMPLETE.md` - Implementation details
3. Swagger UI - http://localhost:8000/docs
4. ReDoc - http://localhost:8000/redoc

---

**Last Updated:** 2024-01-15
**Status:** Ready for Production Testing
