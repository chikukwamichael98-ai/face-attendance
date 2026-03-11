# 👤 Face Recognition Attendance System

A real-time face recognition attendance system using FaceNet, FastAPI, and MongoDB with support for multiple camera sources (laptop, USB webcams, CCTV/IP cameras).

## ✨ Features

- **🎯 High Accuracy**: FaceNet model with 100% validation accuracy
- **📷 Multi-Camera Support**: CCTV, USB webcams, laptop cameras
- **🔄 Auto Check-in/Check-out**: Intelligent status detection
- **⚡ Real-time Recognition**: MTCNN face detection + InceptionResnetV1 embeddings
- **🗄️ MongoDB Integration**: Efficient storage and retrieval
- **🌐 REST API**: Full CRUD operations for employees and attendance
- **⏰ Smart Throttling**: 30-second cooldown prevents duplicate logs
- **📊 Attendance Analytics**: Track by camera, department, time
- **🔔 Notifications**: Email/SMS alerts for lateness (configurable)

## 🏗️ Architecture

```
Face Recognition Pipeline:
Camera → MTCNN Detection → FaceNet Embedding → L2 Distance Matching → MongoDB Log
```

## 📋 Requirements

- Python 3.10+
- MongoDB 4.0+
- OpenCV compatible camera(s)
- CUDA (optional, for GPU acceleration)

## 🚀 Installation

### 1. Clone Repository
```bash
git clone https://github.com/yourusername/face-attendance.git
cd face-attendance
```

### 2. Create Virtual Environment
```bash
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/Mac
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Setup MongoDB
```bash
# Install MongoDB locally or use MongoDB Atlas
# Default: mongodb://localhost:27017
```

### 5. Prepare Dataset
```bash
# Organize your images:
dataset/
  ├── employee1/
  │   └── images/
  │       ├── img1.jpg
  │       ├── img2.jpg
  │       └── ...
  ├── employee2/
  │   └── images/
  │       └── ...
```

## 🎓 Training

### Train FaceNet Model
```bash
python scripts/train_facenet.py
```

**Training Results:**
- Epochs: 15
- Final Loss: 0.0123
- Validation Accuracy: 100%
- Model saved: `runs/facenet/best_model.pt`

### Save Embeddings to MongoDB
```bash
python scripts/save_embeddings_to_mongo.py
python scripts/create_employees_collection.py
```

## 🖥️ API Server

### Start Server
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### API Documentation
Access interactive docs at: `http://localhost:8000/docs`

## 📡 API Endpoints

### **Employees**
```bash
GET    /employees/          # List all employees
GET    /employees/{emp_id}  # Get employee details
POST   /employees/          # Create new employee
PUT    /employees/{emp_id}  # Update employee
DELETE /employees/{emp_id}  # Delete employee
```

### **Attendance**
```bash
POST   /attendance/log      # Manual attendance log
GET    /attendance/recent   # Get recent records
```

### **Multi-Camera**
```bash
GET    /live/status         # System status
POST   /live/add            # Add camera
DELETE /live/remove/{id}    # Remove camera
GET    /live/list           # List all cameras
GET    /live/recognize/{id} # Recognize from camera
```

## 🎥 Camera Setup

### Add Laptop Camera
```bash
curl -X POST "http://localhost:8000/live/add?camera_id=laptop&camera_source=0"
```

### Add USB Webcam
```bash
curl -X POST "http://localhost:8000/live/add?camera_id=usb_cam&camera_source=1"
```

### Add CCTV/IP Camera
```bash
curl -X POST "http://localhost:8000/live/add" \
  -d "camera_id=entrance" \
  -d "camera_source=rtsp://admin:password@192.168.1.100:554/stream"
```

### Start Recognition
```bash
curl "http://localhost:8000/live/recognize/laptop"
```

## 🧪 Testing

### Test API Endpoints
```bash
python scripts/test_api.py
```

### Test CRUD Operations
```bash
python scripts/test_crud.py
```

### Test Multi-Camera
```bash
python scripts/test_multi_camera.py
```

### Live Recognition (Script)
```bash
python scripts/live_recognition.py \
  --mongo-uri mongodb://localhost:27017 \
  --mongo-db face_attendance \
  --threshold 0.7
```

## 📊 Database Schema

### Employees Collection
```json
{
  "employee_id": "EMP001",
  "name": "John Doe",
  "role": "Software Engineer",
  "department": "AI & Machine Vision",
  "phone": "+1234567890",
  "email": "john@company.com",
  "shift_start": "09:00",
  "shift_end": "17:00",
  "employment_status": "active",
  "leave_status": "none",
  "embedding": [512 floats],
  "total_training_samples": 56,
  "label": 0,
  "created_at": "2025-12-15T10:00:00",
  "updated_at": "2025-12-15T10:00:00"
}
```

### Attendance Collection
```json
{
  "employee_id": "EMP001",
  "name": "John Doe",
  "department": "Engineering",
  "timestamp": "2025-12-15T09:05:30",
  "status": "check-in",
  "camera_id": "entrance",
  "confidence_distance": 0.45
}
```

## ⚙️ Configuration

### Recognition Threshold
- Default: `0.7` (L2 distance)
- Lower = stricter matching
- Higher = more lenient matching

### Throttling
- Default: `30 seconds`
- Prevents duplicate recognitions

### Face Detection
- Model: MTCNN
- Confidence: `0.9`
- Padding: `20px`

## 🔧 Troubleshooting

### Camera Not Opening
```bash
# Test camera access
python -c "import cv2; cap = cv2.VideoCapture(0); print(cap.isOpened())"
```

### MongoDB Connection Error
```bash
# Check MongoDB is running
mongosh --eval "db.version()"
```

### Low Recognition Accuracy
- Add more training images (50+ per person)
- Ensure good lighting in images
- Use frontal face images
- Retrain model with new data

## 📁 Project Structure

```
face-attendance/
├── app/
│   ├── main.py              # FastAPI application
│   ├── models.py            # Pydantic models
│   ├── db.py                # MongoDB connection
│   ├── notifications.py     # Email/SMS alerts
│   └── routers/
│       ├── employees.py     # Employee CRUD
│       ├── attendance.py    # Attendance logging
│       ├── embeddings.py    # Embedding management
│       ├── recognize.py     # Face recognition
│       └── live_multi.py    # Multi-camera support
├── scripts/
│   ├── train_facenet.py                 # Training script
│   ├── save_embeddings_to_mongo.py      # DB save script
│   ├── create_employees_collection.py   # Employee setup
│   ├── live_recognition.py              # Live detection
│   ├── test_api.py                      # API tests
│   ├── test_crud.py                     # CRUD tests
│   └── test_multi_camera.py             # Camera tests
├── dataset/                 # Training images
├── runs/                    # Model checkpoints
├── requirements.txt         # Dependencies
└── README.md               # Documentation
```

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add AmazingFeature'`)
4. Push to branch (`git push origin feature/AmazingFeature`)
5. Open Pull Request

## 📝 License

This project is licensed under the MIT License.

## 👥 Authors

- Your Name - Initial work

## 🙏 Acknowledgments

- FaceNet by Google
- MTCNN for face detection
- FastAPI framework
- MongoDB for data storage

## 📞 Support

For issues and questions, please open an issue on GitHub.

---

**Built with ❤️ using Python, PyTorch, FastAPI, and MongoDB**
