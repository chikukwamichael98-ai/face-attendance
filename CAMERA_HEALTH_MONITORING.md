# 🏥 CCTV Health Monitoring System

Comprehensive camera health monitoring system for the Face Attendance application with real-time status tracking, historical data logging, and automated alerting.

## 📋 Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [API Endpoints](#api-endpoints)
- [Configuration](#configuration)
- [Monitoring Metrics](#monitoring-metrics)
- [Alert System](#alert-system)
- [Usage Examples](#usage-examples)
- [Database Schema](#database-schema)
- [Troubleshooting](#troubleshooting)

## ✨ Features

### Core Capabilities

- **Real-time Health Monitoring**: Continuous monitoring of all registered cameras
- **Detailed Metrics**: Response time, FPS, resolution, uptime tracking
- **Historical Data**: MongoDB-backed health history with configurable retention
- **Smart Retry Logic**: Exponential backoff for transient failures
- **Alert System**: Email/SMS notifications for critical issues
- **Performance Analysis**: Aggregate statistics and uptime reports
- **Manual Testing**: On-demand health checks for troubleshooting

### Health Status Levels

- **🟢 Online**: Camera accessible and performing normally
- **🟡 Degraded**: Camera accessible but with performance issues
- **🔴 Offline**: Camera inaccessible or failing health checks
- **⚪ Unknown**: No health data available yet

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                   Camera Health Monitor                      │
│                    (Background Thread)                       │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       │ Every 60 seconds
                       ▼
         ┌─────────────────────────────┐
         │  Check Each Camera          │
         │  - Connection Test          │
         │  - Response Time            │
         │  - Frame Rate (FPS)         │
         │  - Resolution               │
         └──────────┬──────────────────┘
                    │
                    ├──► MongoDB (Health Logs)
                    ├──► In-Memory Cache
                    └──► Alert System (if issues detected)
                         │
                         └──► Email/SMS Notifications
```

## 🔌 API Endpoints

### 1. Get All Cameras Health

```http
GET /camera-health/
```

**Response:**
```json
{
  "timestamp": "2025-01-15T10:30:00",
  "total_cameras": 3,
  "cameras": {
    "entrance_cctv": {
      "camera_id": "entrance_cctv",
      "camera_source": "rtsp://192.168.1.100:554/stream",
      "status": "online",
      "is_accessible": true,
      "response_time_ms": 245.67,
      "frame_rate": 25.3,
      "resolution": "1920x1080",
      "uptime_percentage": 99.8,
      "error_count": 0,
      "consecutive_failures": 0,
      "last_check_time": "2025-01-15T10:29:45"
    }
  }
}
```

### 2. Get Specific Camera Health

```http
GET /camera-health/{camera_id}
```

**Example:**
```bash
curl http://localhost:8000/camera-health/entrance_cctv
```

### 3. Get Camera Health History

```http
GET /camera-health/{camera_id}/history?hours=24
```

**Parameters:**
- `hours`: Number of hours of history (1-168, default: 24)

**Example:**
```bash
curl "http://localhost:8000/camera-health/entrance_cctv/history?hours=48"
```

### 4. Manual Health Check

```http
POST /camera-health/{camera_id}/test
```

Triggers an immediate health check outside the regular monitoring cycle.

**Example:**
```bash
curl -X POST http://localhost:8000/camera-health/entrance_cctv/test
```

### 5. Get Active Alerts

```http
GET /camera-health/alerts/active
```

**Response:**
```json
{
  "timestamp": "2025-01-15T10:30:00",
  "total_alerts": 2,
  "critical_count": 1,
  "warning_count": 1,
  "alerts": [
    {
      "camera_id": "parking_cctv",
      "alert_type": "offline",
      "severity": "critical",
      "message": "Camera is offline: Failed to open camera stream",
      "timestamp": "2025-01-15T10:25:00",
      "consecutive_failures": 5
    }
  ]
}
```

### 6. Get Health Statistics

```http
GET /camera-health/stats/summary
```

**Response:**
```json
{
  "total_cameras": 5,
  "online_cameras": 3,
  "offline_cameras": 1,
  "degraded_cameras": 1,
  "average_uptime": 96.5,
  "cameras_with_issues": ["parking_cctv", "lobby_cctv"]
}
```

### 7. Get Uptime Report

```http
GET /camera-health/stats/uptime?hours=24
```

**Parameters:**
- `hours`: Time period for uptime calculation (1-168, default: 24)

## ⚙️ Configuration

### Environment Variables

```bash
# MongoDB Configuration
MONGO_URI=mongodb://localhost:27017
MONGO_DB=face_attendance

# Email Notifications (Optional)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASS=your-app-password
SMTP_FROM=alerts@yourcompany.com
ADMIN_EMAILS=admin1@company.com,admin2@company.com

# SMS Notifications (Optional)
TWILIO_ACCOUNT_SID=your-account-sid
TWILIO_AUTH_TOKEN=your-auth-token
TWILIO_FROM=+1234567890
```

### Health Check Configuration

Edit `face-attendance/utils/camera_health.py`:

```python
# Health check interval (seconds)
HEALTH_CHECK_INTERVAL = 60

# Connection timeout (seconds)
CONNECTION_TIMEOUT = 10

# Retry configuration
MAX_RETRY_ATTEMPTS = 3
RETRY_DELAY = 2  # seconds

# Alert thresholds
LATENCY_WARNING_MS = 1000   # 1 second
LATENCY_CRITICAL_MS = 3000  # 3 seconds
FPS_WARNING = 10            # frames per second
CONSECUTIVE_FAILURE_ALERT = 3
```

## 📊 Monitoring Metrics

### Response Time
- **Measurement**: Time to establish connection and read first frame
- **Warning Threshold**: > 1000ms
- **Critical Threshold**: > 3000ms

### Frame Rate (FPS)
- **Measurement**: Frames per second over 30-frame sample
- **Warning Threshold**: < 10 FPS
- **Optimal Range**: 20-30 FPS

### Uptime Percentage
- **Calculation**: (Successful checks / Total checks) × 100
- **Time Period**: Configurable (default: 24 hours)
- **Target**: > 99%

### Resolution
- **Detection**: Automatic from frame dimensions
- **Format**: WIDTHxHEIGHT (e.g., "1920x1080")

## 🚨 Alert System

### Alert Types

1. **Camera Offline (Critical)**
   - Triggered when camera is inaccessible
   - Sent after 3 consecutive failures
   - Email notification to admins

2. **Camera Degraded (Warning)**
   - High latency (> 1000ms)
   - Low FPS (< 10)
   - Email notification to admins

3. **Camera Recovered (Info)**
   - Sent when camera returns to normal
   - Includes downtime duration

4. **Multiple Cameras Offline (Critical)**
   - Triggered when 2+ cameras offline simultaneously
   - May indicate network/system issue

### Notification Functions

```python
from app.notifications import (
    notify_camera_offline,
    notify_camera_degraded,
    notify_camera_recovered,
    notify_multiple_cameras_offline
)

# Example: Send offline alert
notify_camera_offline(
    camera_id="entrance_cctv",
    error_message="Connection timeout",
    consecutive_failures=5
)
```

## 💡 Usage Examples

### Adding a Camera

```bash
# Add CCTV camera
curl -X POST "http://localhost:8000/live/add" \
  -d "camera_id=entrance_cctv" \
  -d "camera_source=rtsp://admin:pass@192.168.1.100:554/stream"

# Add USB webcam
curl -X POST "http://localhost:8000/live/add?camera_id=usb_cam&camera_source=1"
```

### Monitoring Dashboard Script

```python
import requests
import time

def monitor_cameras():
    while True:
        response = requests.get("http://localhost:8000/camera-health/")
        data = response.json()
        
        print(f"\n=== Camera Health Status ===")
        for cam_id, health in data['cameras'].items():
            status_emoji = {
                'online': '🟢',
                'degraded': '🟡',
                'offline': '🔴'
            }.get(health['status'], '⚪')
            
            print(f"{status_emoji} {cam_id}: {health['status']}")
            print(f"   Uptime: {health['uptime_percentage']}%")
            print(f"   Response: {health['response_time_ms']}ms")
        
        time.sleep(60)

if __name__ == "__main__":
    monitor_cameras()
```

### Check for Issues

```bash
# Get cameras with issues
curl http://localhost:8000/camera-health/alerts/active | jq '.alerts'

# Get detailed stats
curl http://localhost:8000/camera-health/stats/summary | jq
```

## 🗄️ Database Schema

### camera_health_logs Collection

```javascript
{
  "_id": ObjectId("..."),
  "camera_id": "entrance_cctv",
  "timestamp": ISODate("2025-01-15T10:30:00Z"),
  "status": "online",
  "is_accessible": true,
  "response_time_ms": 245.67,
  "frame_rate": 25.3,
  "error_message": null,
  "consecutive_failures": 0
}
```

### Indexes

```javascript
// Create indexes for efficient queries
db.camera_health_logs.createIndex({ "camera_id": 1, "timestamp": -1 })
db.camera_health_logs.createIndex({ "timestamp": -1 })
db.camera_health_logs.createIndex({ "status": 1 })
```

## 🔧 Troubleshooting

### Camera Shows as Offline

1. **Check camera connectivity**
   ```bash
   # Test RTSP stream
   ffmpeg -i rtsp://camera-ip:554/stream -frames:v 1 test.jpg
   ```

2. **Verify credentials**
   - Ensure username/password are correct
   - Check if camera requires authentication

3. **Network issues**
   - Ping camera IP address
   - Check firewall rules
   - Verify network connectivity

4. **Manual health check**
   ```bash
   curl -X POST http://localhost:8000/camera-health/{camera_id}/test
   ```

### High Latency Issues

1. **Network bandwidth**
   - Check network congestion
   - Verify available bandwidth

2. **Camera settings**
   - Reduce resolution if possible
   - Adjust frame rate settings

3. **Server resources**
   - Check CPU/memory usage
   - Monitor disk I/O

### No Health Data Available

1. **Check if health monitor is running**
   - Look for "Camera health monitor started" in logs

2. **Verify camera is registered**
   ```bash
   curl http://localhost:8000/live/list
   ```

3. **Check MongoDB connection**
   ```bash
   mongosh --eval "db.version()"
   ```

## 📈 Best Practices

1. **Regular Monitoring**
   - Check health dashboard daily
   - Review uptime reports weekly
   - Analyze trends monthly

2. **Alert Configuration**
   - Set up email notifications
   - Configure appropriate thresholds
   - Test alert system regularly

3. **Maintenance**
   - Clean up old health logs (> 30 days)
   - Update camera firmware
   - Review and optimize network

4. **Documentation**
   - Document camera locations
   - Maintain camera credentials securely
   - Keep network diagrams updated

## 🔗 Related Documentation

- [Main README](README.md)
- [API Documentation](http://localhost:8000/docs)
- [Face Recognition System](README.md#face-recognition)

## 📞 Support

For issues or questions:
- Check logs: `tail -f logs/camera_health.log`
- Review API docs: http://localhost:8000/docs
- Open GitHub issue

---

**Built with ❤️ for reliable CCTV monitoring**
