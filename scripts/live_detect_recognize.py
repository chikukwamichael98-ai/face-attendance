import cv2
import torch
import numpy as np
from facenet_pytorch import MTCNN, InceptionResnetV1
from pymongo import MongoClient
from datetime import datetime, timedelta
from typing import Dict

print("=" * 60)
print("LIVE FACE DETECTION & RECOGNITION")
print("=" * 60)

# Initialize models
device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
print(f"Using device: {device}")

mtcnn = MTCNN(keep_all=True, device=device)
facenet = InceptionResnetV1(pretrained='vggface2').eval().to(device)

# MongoDB connection
client = MongoClient('mongodb://localhost:27017')
db = client['face_attendance']
employees_col = db['employees']
attendance_col = db['attendance']

# Load employees
print("Loading employees from database...")
employees = {}
for emp in employees_col.find({}):
    if 'embedding' in emp:
        employees[emp['employee_id']] = {
            'name': emp['name'],
            'embedding': np.array(emp['embedding']),
            'department': emp.get('department', 'N/A')
        }
print(f"✅ Loaded {len(employees)} employees")

# Throttling
last_recognition: Dict[str, datetime] = {}
THROTTLE_SECONDS = 30
THRESHOLD = 1.15  # Updated for live camera: between 1.1 and 1.2

def get_face_embedding(face_img):
    """Extract embedding from face image"""
    face_img = cv2.cvtColor(face_img, cv2.COLOR_BGR2RGB)
    face_tensor = torch.tensor(face_img).permute(2, 0, 1).float().unsqueeze(0).to(device)
    face_tensor = (face_tensor - 127.5) / 128.0
    
    with torch.no_grad():
        embedding = facenet(face_tensor).cpu().numpy()[0]
    
    embedding = embedding / np.linalg.norm(embedding)
    return embedding

def recognize_face(embedding):
    """Find best matching employee"""
    best_distance = float('inf')
    best_emp_id = None

    for emp_id, emp_data in employees.items():
        known_embedding = emp_data['embedding']
        distance = np.linalg.norm(embedding - known_embedding)
        if distance < best_distance:
            best_distance = distance
            best_emp_id = emp_id

        # Debug print for Michael
        if emp_data['name'].lower() == "michael":
            print("Embedding for Michael:")
            print(embedding)

    if best_distance > THRESHOLD:
        return None, best_distance

    return best_emp_id, best_distance

def log_attendance(emp_id, camera_id="laptop"):
    """Log attendance to MongoDB"""
    now = datetime.now()
    
    # Check throttling
    if emp_id in last_recognition:
        time_diff = (now - last_recognition[emp_id]).total_seconds()
        if time_diff < THROTTLE_SECONDS:
            return False, "throttled"
    
    last_recognition[emp_id] = now
    
    # Determine check-in/check-out
    last_record = attendance_col.find_one(
        {"employee_id": emp_id},
        sort=[("timestamp", -1)]
    )
    
    if not last_record or last_record.get("status") == "check-out":
        status = "check-in"
    else:
        status = "check-out"
    
    # Log attendance
    emp_data = employees[emp_id]
    attendance_col.insert_one({
        "employee_id": emp_id,
        "name": emp_data['name'],
        "department": emp_data['department'],
        "timestamp": now,
        "camera_id": camera_id,
        "status": status
    })
    
    return True, status

# Open camera
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("❌ ERROR: Cannot open camera!")
    exit()

print("✅ Camera opened successfully")
print("\nControls:")
print("  'q' - Quit")
print("  's' - Save frame")
print("\nShowing live detection & recognition...")
print("-" * 60)

frame_count = 0
while True:
    ret, frame = cap.read()
    if not ret:
        print("❌ Failed to grab frame")
        break

    frame_count += 1
    display = frame.copy()

    # Detect faces every 3 frames
    if frame_count % 3 == 0:
        boxes, probs = mtcnn.detect(frame)

        if boxes is not None:
            for box, prob in zip(boxes, probs):
                if prob > 0.9:
                    x1, y1, x2, y2 = [int(b) for b in box]

                    h, w = frame.shape[:2]
                    x1_pad = max(0, x1 - 20)
                    y1_pad = max(0, y1 - 20)
                    x2_pad = min(w, x2 + 20)
                    y2_pad = min(h, y2 + 20)

                    face = frame[y1_pad:y2_pad, x1_pad:x2_pad]

                    if face.size > 0:
                        face_resized = cv2.resize(face, (160, 160))
                        embedding = get_face_embedding(face_resized)

                        emp_id, distance = recognize_face(embedding)

                        if emp_id:
                            emp_data = employees[emp_id]
                            name = emp_data['name']

                            logged, status = log_attendance(emp_id)

                            color = (0, 255, 0)
                            cv2.rectangle(display, (x1, y1), (x2, y2), color, 2)

                            label = f"{name} ({distance:.3f})"
                            cv2.putText(display, label, (x1, y1-30),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

                            if logged:
                                print(f"✅ {name} - {status.upper()} - Distance: {distance:.4f}")

                        else:
                            color = (0, 255, 255)
                            cv2.rectangle(display, (x1, y1), (x2, y2), color, 2)
                            cv2.putText(display, f"Unknown ({distance:.3f})",
                                        (x1, y1-10),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

    # ===== Overlay =====
    cv2.putText(display, "Press 'q' to quit | 's' to save", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

    cv2.putText(display,
                f"Employees: {len(employees)} | Threshold: {THRESHOLD}",
                (10, 60),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                (255, 255, 255), 2)

    cv2.imshow('Live Detection & Recognition', display)

    # ===== Keyboard =====
    key = cv2.waitKey(1) & 0xFF

    if key == ord('q'):
        break
    elif key == ord('s'):
        filename = f'capture_{datetime.now().strftime("%Y%m%d_%H%M%S")}.jpg'
        cv2.imwrite(filename, display)
        print(f"✅ Saved frame to {filename}")
        if key == ord('q'):
            break
        elif key == ord('s'):
            filename = f'capture_{datetime.now().strftime("%Y%m%d_%H%M%S")}.jpg'
            cv2.imwrite(filename, display)
            print(f"✅ Saved frame to {filename}")
print("LIVE RECOGNITION COMPLETED")
print("=" * 60)        