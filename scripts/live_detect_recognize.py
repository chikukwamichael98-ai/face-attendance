import cv2
import torch
import numpy as np
from facenet_pytorch import MTCNN, InceptionResnetV1
from pymongo import MongoClient
from datetime import datetime
from typing import Dict
from datetime import datetime

print("=" * 60)
print("LIVE FACE DETECTION & RECOGNITION")
print("=" * 60)

# ==============================
# DEVICE + MODELS
# ==============================
device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
print(f"Using device: {device}")

mtcnn = MTCNN(keep_all=True, device=device)
facenet = InceptionResnetV1(pretrained='vggface2').eval().to(device)

# ==============================
# DATABASE
# ==============================
client = MongoClient("mongodb://localhost:27017")
db = client["face_attendance"]
employees_col = db["employees"]
attendance_col = db["attendance"]

# ==============================
# LOAD EMPLOYEES + NORMALIZE EMBEDDINGS ⭐
# ==============================
print("Loading employees from database...")

employees = {}

for emp in employees_col.find({}):
    if "embedding" not in emp:
        continue

    raw_name = emp.get("name")
    emp_id = emp.get("employee_id")

    if emp_id is None or raw_name is None:
        print(f"⚠️ Skipping invalid employee record (missing employee_id or name): {emp}")
        continue

    name = str(raw_name).strip().title()
    if not name or name.lower() == "string":
        print(f"⚠️ Skipping invalid employee record for {emp_id}: invalid name={raw_name!r}")
        continue

    emb = np.array(emp["embedding"], dtype=np.float32)

    if emb.ndim != 1 or emb.size != 512:
        print(f"⚠️ Skipping invalid employee record {emp_id}: embedding shape {emb.shape}")
        continue

    # ⭐ IMPORTANT FIX — normalize DB embeddings
    emb = emb / (np.linalg.norm(emb) + 1e-10)

    employees[str(emp_id)] = {
        "name": name,
        "embedding": emb,
        "department": emp.get("department", "N/A"),
    }

print(f"✅ Loaded {len(employees)} employees")
print("Loaded employees:", ", ".join(f"{eid}:{data['name']}" for eid, data in employees.items()))
if len(employees) == 0:
    print("❌ No valid employee embeddings loaded. Please fix the employees collection and rerun.")
    exit()

# ==============================
# SETTINGS
# ==============================
THRESHOLD = 1.10
THROTTLE_SECONDS = 30
last_recognition: Dict[str, datetime] = {}

# ==============================
# EMBEDDING EXTRACTION
# ==============================
def get_face_embedding(face_img):

    face_img = cv2.cvtColor(face_img, cv2.COLOR_BGR2RGB)

    face_tensor = (
        torch.tensor(face_img)
        .permute(2, 0, 1)
        .float()
        .unsqueeze(0)
        .to(device)
    )

    face_tensor = (face_tensor - 127.5) / 128.0

    with torch.no_grad():
        embedding = facenet(face_tensor).cpu().numpy()[0]

    # normalize live embedding
    embedding = embedding / (np.linalg.norm(embedding) + 1e-10)

    return embedding


# ==============================
# FACE RECOGNITION
# ==============================
def recognize_face(embedding):

    best_distance = float("inf")
    best_emp_id = None

    for emp_id, emp_data in employees.items():
        known_embedding = emp_data["embedding"]

        distance = np.linalg.norm(embedding - known_embedding)

        if distance < best_distance:
            best_distance = distance
            best_emp_id = emp_id

    if best_distance <= THRESHOLD:
        return best_emp_id, best_distance

    return None, best_distance


# ==============================
# ATTENDANCE LOGGER
# ==============================
def log_attendance(emp_id, camera_id="laptop"):

    now = datetime.utcnow()

    # throttle multiple detections
    if emp_id in last_recognition:
        diff = (now - last_recognition[emp_id]).total_seconds()
        if diff < THROTTLE_SECONDS:
            return False, "throttled"

    last_recognition[emp_id] = now

    today = datetime.utcnow().strftime("%Y-%m-%d")

    last_record = attendance_col.find_one({
       "employee_id": emp_id,
       "date": today
})

    status = (
        "check-in"
        if not last_record or last_record.get("status") == "check-out"
        else "check-out"
    )

    emp_data = employees[emp_id]

    today = datetime.utcnow().strftime("%Y-%m-%d")
    now = datetime.utcnow()

    attendance = attendance_col.find_one({
    "employee_id": emp_id,
    "date": today
})

    if attendance is None:

        attendance_col.insert_one(
          {
              "employee_id": emp_id,
               "employee_name": emp_data["name"],
               "date": today,
               "check_in": now,
               "check_out": None,
              "status": "present"
        }
    )

        return True, "present"


    elif attendance.get("check_out") is None:

        attendance_col.update_one(
        {
            "employee_id": emp_id,
            "date": today
        },
        {
            "$set": {
                "check_out": now,
                "status": "checked_out"
            }
        }
    )

        return True, "checked_out"

 
    return True, attendance.get("status")


# ==============================
# CAMERA
# ==============================
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)

if not cap.isOpened():
    print("❌ ERROR: Cannot open camera!")
    exit()

print("✅ Camera opened successfully")
print("Press 'q' to quit | 's' to save frame")
print("-" * 60)

frame_count = 0

# ==============================
# MAIN LOOP
# ==============================
while True:

    ret, frame = cap.read()
    if not ret:
        break

    frame_count += 1
    display = frame.copy()

    # detect every 3 frames
    if frame_count % 3 == 0:

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        boxes, probs = mtcnn.detect(rgb_frame)

        if boxes is not None:
            for box, prob in zip(boxes, probs):

                if prob < 0.9:
                    continue

                x1, y1, x2, y2 = [int(b) for b in box]

                h, w = frame.shape[:2]
                x1 = max(0, x1 - 20)
                y1 = max(0, y1 - 20)
                x2 = min(w, x2 + 20)
                y2 = min(h, y2 + 20)

                face = frame[y1:y2, x1:x2]

                if face.size == 0:
                    continue

                face = cv2.resize(face, (160, 160))

                embedding = get_face_embedding(face)
                emp_id, distance = recognize_face(embedding)

                # ======================
                # RECOGNIZED
                # ======================
                if emp_id:

                    emp_data = employees[emp_id]
                    name = emp_data["name"].title()

                    logged, status = log_attendance(emp_id)

                    color = (0, 255, 0)
                    label = f"{name} ({distance:.3f})"

                    if logged:
                        print(
                            f"✅ {name} - {status.upper()} - Distance: {distance:.4f}"
                        )
                    else:
                        print(
                            f"⏳ {name} - throttled - Distance: {distance:.4f}"
                        )

                # ======================
                # UNKNOWN
                # ======================
                else:
                    color = (0, 255, 255)
                    label = f"Unknown ({distance:.3f})"

                cv2.rectangle(display, (x1, y1), (x2, y2), color, 2)
                cv2.putText(
                    display,
                    label,
                    (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    color,
                    2,
                )

    # overlay info
    cv2.putText(
        display,
        f"Employees: {len(employees)} | Threshold: {THRESHOLD}",
        (10, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (255, 255, 255),
        2,
    )

    cv2.imshow("Live Detection & Recognition", display)

    key = cv2.waitKey(1) & 0xFF

    if key == ord("q"):
        break

    elif key == ord("s"):
        filename = f"capture_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        cv2.imwrite(filename, display)
        print(f"✅ Saved frame: {filename}")

# ==============================
# CLEANUP
# ==============================
cap.release()
cv2.destroyAllWindows()

print("LIVE RECOGNITION COMPLETED")
print("=" * 60)