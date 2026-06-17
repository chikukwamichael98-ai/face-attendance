from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
import cv2
import torch
import numpy as np
from datetime import datetime, timedelta
from app.db import employees_collection, attendance_collection
from facenet_pytorch import MTCNN, InceptionResnetV1
from pymongo import MongoClient
from typing import Dict
import asyncio

router = APIRouter(prefix="/live", tags=["live"])

# Initialize face detection and recognition models
device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
mtcnn = MTCNN(keep_all=True, device=device)
facenet = InceptionResnetV1(pretrained='vggface2').eval().to(device)

# Dictionary of all cameras
CAMERAS = {}   # {"cam_1": "rtsp://...", "cam_2": 0}

# Throttling: prevent duplicate recognition within 30 seconds
last_recognition: Dict[str, datetime] = {}

def get_face_embedding(face_img):
    """Extract embedding from face image"""
    face_img = cv2.cvtColor(face_img, cv2.COLOR_BGR2RGB)
    face_tensor = torch.tensor(face_img).permute(2, 0, 1).float().unsqueeze(0).to(device)
    face_tensor = (face_tensor - 127.5) / 128.0
    
    with torch.no_grad():
        embedding = facenet(face_tensor).cpu().numpy()[0]
    
    # L2 normalize
    embedding = embedding / np.linalg.norm(embedding)
    return embedding

def find_best_match(query_emb, threshold=1.15):
    """Find best matching employee using L2 distance"""
    best_distance = float('inf')
    best_emp = None
    
    # Use sync client for this function
    client = MongoClient('mongodb://localhost:27017')
    db = client['face_attendance']
    employees = db['employees']
    
    for employee in employees.find({}):
        if 'embedding' not in employee:
            continue
            
        stored_emb = np.array(employee['embedding'])
        distance = np.linalg.norm(query_emb - stored_emb)
        
        if distance < best_distance:
            best_distance = distance
            best_emp = employee
    
    client.close()
    
    if best_distance > threshold:
        return None, best_distance
    
    return best_emp, best_distance


# -------------------------------------------
# SYSTEM ENDPOINTS
# -------------------------------------------

@router.get("/status")
async def status():
    return {"system": "ready", "cameras_loaded": list(CAMERAS.keys())}


@router.post("/add")
async def add_camera(camera_id: str, camera_source: str):
    """
    camera_source examples:
    - "0" for laptop camera
    - "1" for USB webcam
    - "rtsp://IP:554/stream" for CCTV
    - "http://192.168.0.10:8080/video"
    """
    if camera_id in CAMERAS:
        raise HTTPException(400, "Camera ID already exists.")

    # convert numeric cameras
    if camera_source.isnumeric():
        camera_source = int(camera_source)

    CAMERAS[camera_id] = camera_source
    return {"added": camera_id, "source": camera_source}


@router.delete("/remove/{camera_id}")
async def remove_camera(camera_id: str):
    if camera_id not in CAMERAS:
        raise HTTPException(404, "Camera not found.")
    del CAMERAS[camera_id]
    return {"removed": camera_id}


@router.get("/list")
async def list_cameras():
    return {"cameras": CAMERAS}


# -------------------------------------------
# MULTI-CAMERA RECOGNITION
# -------------------------------------------

@router.get("/recognize/{camera_id}")
async def recognize_from_camera(camera_id: str):
    """Recognize faces from a specific camera"""
    if camera_id not in CAMERAS:
        raise HTTPException(404, "Camera does not exist.")

    cap = cv2.VideoCapture(CAMERAS[camera_id])
    ok, frame = cap.read()
    cap.release()

    if not ok:
        raise HTTPException(500, "Camera stream error.")

    # Detect faces using MTCNN
    boxes, probs = mtcnn.detect(frame)
    
    if boxes is None:
        return {"camera": camera_id, "recognized": []}

    recognized = []
    now = datetime.utcnow()

    for box, prob in zip(boxes, probs):
        if prob < 0.9:  # Skip low confidence detections
            continue
            
        x1, y1, x2, y2 = [int(b) for b in box]
        
        # Add padding
        h, w = frame.shape[:2]
        x1 = max(0, x1 - 20)
        y1 = max(0, y1 - 20)
        x2 = min(w, x2 + 20)
        y2 = min(h, y2 + 20)
        
        face = frame[y1:y2, x1:x2]
        
        if face.size == 0:
            continue

        # Resize face for FaceNet
        face_resized = cv2.resize(face, (160, 160))
        embedding = get_face_embedding(face_resized)
        
        # Find matching employee
        # Use a threshold between 1.1 and 1.2 for live camera recognition
        threshold = 1.15  # Default value
        # Optionally, allow dynamic threshold via query param (if using FastAPI endpoint)
        # For now, set to 1.1, but you can adjust as needed
        employee, distance = find_best_match(embedding, threshold=threshold)
        
        if employee:
            emp_id = employee['employee_id']
            
            # Check throttling
            if emp_id in last_recognition:
                time_diff = (now - last_recognition[emp_id]).total_seconds()
                if time_diff < 30:
                    continue  # Skip, recognized too recently
            
            # Update last recognition time
            last_recognition[emp_id] = now
            
            # Determine check-in/check-out status
            # Use sync client for database operations
            client = MongoClient('mongodb://localhost:27017')
            db = client['face_attendance']
            attendance_col = db['attendance']
            
            last_record = attendance_col.find_one(
                {"employee_id": emp_id},
                sort=[("timestamp", -1)]
            )
            
            if not last_record or last_record.get("status") == "check-out":
                status = "check-in"
            else:
                status = "check-out"
            
            # Log attendance
            attendance_col.insert_one({
                "employee_id": emp_id,
                "employee_name": employee.get("name"),
                "department": employee.get("department"),
                "timestamp": now,
                "camera_id": camera_id,
                "status": status,
                "confidence_distance": float(distance)
            })
            
            client.close()
            
            recognized.append({
                "employee_id": emp_id,
                "name": employee.get("name"),
                "department": employee.get("department"),
                "status": status,
                "camera": camera_id,
                "distance": float(distance),
                "timestamp": now.isoformat()
            })

    return {"camera": camera_id, "recognized": recognized, "total_faces": len(boxes)}
