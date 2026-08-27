from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
import cv2
import torch
import numpy as np
from datetime import datetime
from pymongo import MongoClient
from facenet_pytorch import MTCNN, InceptionResnetV1
from app.services.attendance_service import (
    record_attendance_event,
    AttendanceConflictError,
)

router = APIRouter(prefix="/live", tags=["live"])

# Models
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
mtcnn = MTCNN(keep_all=True, device=device)
facenet = InceptionResnetV1(pretrained="vggface2").eval().to(device)

# Camera
CAMERAS = {"laptop": 0}

# Settings
FACE_THRESHOLD = 0.90
MATCH_THRESHOLD = 1.15
COOLDOWN = 30
last_recognition = {}


def embedding(face):
    face = cv2.cvtColor(face, cv2.COLOR_BGR2RGB)
    tensor = torch.tensor(face).permute(2, 0, 1).float()
    tensor = tensor.unsqueeze(0).to(device)
    tensor = (tensor - 127.5) / 128.0

    with torch.no_grad():
        emb = facenet(tensor).cpu().numpy()[0]

    return emb / np.linalg.norm(emb)


def find_match(query):
    client = MongoClient("mongodb://localhost:27017")
    employees = client["face_attendance"]["employees"]

    best = None
    best_distance = float("inf")

    try:
        for employee in employees.find({}):
            stored = employee.get("embedding")

            if stored is None:
                continue

            stored = np.asarray(stored, dtype=np.float32)

            if stored.shape != query.shape:
                continue

            distance = np.linalg.norm(query - stored)

            if distance < best_distance:
                best_distance = distance
                best = employee

        if best_distance <= MATCH_THRESHOLD:
            return best, best_distance

        return None, best_distance

    finally:
        client.close()


def draw_text(frame, text, x, y, color):
    cv2.rectangle(
        frame,
        (x, y - 30),
        (x + len(text) * 11 + 15, y),
        color,
        -1,
    )

    cv2.putText(
        frame,
        text,
        (x + 7, y - 8),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (255, 255, 255),
        2,
        cv2.LINE_AA,
    )


def process_frame(frame, camera_id):
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    boxes, probabilities = mtcnn.detect(rgb)

    face_count = 0

    if boxes is not None:
        for box, probability in zip(boxes, probabilities):

            if probability is None or probability < FACE_THRESHOLD:
                continue

            face_count += 1

            x1, y1, x2, y2 = map(int, box)

            h, w = frame.shape[:2]

            x1 = max(0, x1 - 20)
            y1 = max(0, y1 - 20)
            x2 = min(w, x2 + 20)
            y2 = min(h, y2 + 20)

            face = frame[y1:y2, x1:x2]

            if face.size == 0:
                continue

            try:
                face = cv2.resize(face, (160, 160))
                emb = embedding(face)
                employee, distance = find_match(emb)
            except Exception as e:
                print("Recognition error:", e)
                employee = None
                distance = 0

            if employee:
                name = employee.get("name", "Unknown")
                employee_id = employee.get("employee_id", "N/A")

                color = (0, 220, 80)

                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    color,
                    3,
                )

                draw_text(
                    frame,
                    f"{name} | ID: {employee_id}",
                    x1,
                    y1,
                    (0, 130, 60),
                )

                cv2.putText(
                    frame,
                    f"Match: {distance:.2f}",
                    (x1, y2 + 25),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    color,
                    2,
                )

                # Attendance
                now = datetime.utcnow()
                last = last_recognition.get(employee_id)

                if not last or (now - last).total_seconds() >= COOLDOWN:
                    try:
                        record_attendance_event(
                            employee_id,
                            name,
                            timestamp=now,
                            source=f"live:{camera_id}",
                            notes=f"camera={camera_id}",
                            write_event_log=True,
                        )

                        last_recognition[employee_id] = now

                    except AttendanceConflictError:
                        last_recognition[employee_id] = now

                    except Exception as e:
                        print("Attendance error:", e)

            else:
                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    (0, 165, 255),
                    3,
                )

                draw_text(
                    frame,
                    "UNKNOWN",
                    x1,
                    y1,
                    (0, 100, 180),
                )

    # Top bar
    cv2.rectangle(
        frame,
        (0, 0),
        (frame.shape[1], 55),
        (15, 20, 30),
        -1,
    )

    cv2.putText(
        frame,
        "● LIVE",
        (20, 36),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (0, 0, 255),
        2,
    )

    cv2.putText(
        frame,
        f"Camera: {camera_id}",
        (130, 36),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (255, 255, 255),
        2,
    )

    cv2.putText(
        frame,
        f"Faces: {face_count}",
        (frame.shape[1] - 130, 36),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (100, 220, 255),
        2,
    )

    return frame


def generate_frames(camera_id):
    cap = cv2.VideoCapture(CAMERAS[camera_id])

    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    if not cap.isOpened():
        return

    try:
        while True:
            success, frame = cap.read()

            if not success:
                break

            frame = process_frame(frame, camera_id)

            success, buffer = cv2.imencode(
                ".jpg",
                frame,
                [cv2.IMWRITE_JPEG_QUALITY, 85],
            )

            if not success:
                continue

            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n"
                + buffer.tobytes()
                + b"\r\n"
            )

    finally:
        cap.release()


@router.get("/status")
async def status():
    return {
        "system": "ready",
        "cameras_loaded": list(CAMERAS.keys()),
        "recognition": "enabled",
    }


@router.get("/list")
async def list_cameras():
    return {"cameras": CAMERAS}


@router.get("/stream/{camera_id}")
async def stream_camera(camera_id: str):

    if camera_id not in CAMERAS:
        raise HTTPException(404, "Camera does not exist")

    return StreamingResponse(
        generate_frames(camera_id),
        media_type="multipart/x-mixed-replace; boundary=frame",
        headers={
            "Cache-Control": "no-cache",
            "Pragma": "no-cache",
        },
    )