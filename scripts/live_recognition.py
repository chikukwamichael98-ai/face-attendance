"""Simple webcam live recognizer using facenet-pytorch for detection + embedding.

Logs attendance to MongoDB when a known face is detected.
"""
import argparse
import cv2
from facenet_pytorch import MTCNN, InceptionResnetV1
from pymongo import MongoClient
import numpy as np
import time
from datetime import datetime

def update_daily_attendance(att_col, emp_id, emp_name, distance):
    print("DEBUG ATTENDANCE FUNCTION CALLED")
    print("COLLECTION:", att_col.name)
    print("DATABASE:", att_col.database.name)
    today = datetime.utcnow().strftime("%Y-%m-%d")
    now = datetime.utcnow()

    attendance = att_col.find_one({
        "employee_id": emp_id,
        "date": today
    })

    if attendance is None:
        att_col.insert_one({
            "employee_id": emp_id,
            "employee_name": emp_name,
            "date": today,
            "check_in": now,
            "check_out": None,
            "status": "present",
            "confidence": float(1.0 - distance),
            "distance": float(distance)
        })

        print(f"✓ CHECK-IN: {emp_name}")
        return

    if attendance.get("check_out") is None:
        att_col.update_one(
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

        print(f"✓ CHECK-OUT: {emp_name}")
        return

    print(f"{emp_name} already completed attendance today.")


def live(mongo_uri, mongo_db, threshold=0.6):
    mtcnn = MTCNN(keep_all=True, image_size=160)
    resnet = InceptionResnetV1(pretrained='vggface2').eval()
    client = MongoClient(mongo_uri)
    db = client[mongo_db]
    emp_col = db['employees']
    att_col = db['attendance']
    print(f"DEBUG: using MongoDB collection '{emp_col.name}' in database '{mongo_db}'")
    print("DEBUG: loading embeddings with query: emp_col.find({})")

    # load known embeddings into memory from MongoDB employees collection
    known = {}
    employee_names = {}
    for d in emp_col.find({}):
        if 'embedding' not in d:
            continue

        eid = d.get('employee_id')
        name = d.get('name')
        if eid is None or name is None:
            print(f"DEBUG: skipping invalid employee doc: {d}")
            continue

        emb = np.array(d['embedding'], dtype=np.float32)
        if emb.ndim != 1 or emb.size != 512:
            print(
                f"DEBUG: skipping invalid embedding for employee_id={eid}: shape={emb.shape}"
            )
            continue

        emb = emb / (np.linalg.norm(emb) + 1e-10)
        known[eid] = emb
        employee_names[eid] = name
        print(
            f"DEBUG: loaded employee_id={eid} name={employee_names[eid]} emb_len={len(emb)}"
        )

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print('Cannot open webcam')
        return

    last_logged = {}
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        # facenet-pytorch expects PIL images; convert via cv2
        from PIL import Image
        pil = Image.fromarray(img)
        boxes, _ = mtcnn.detect(pil)
        if boxes is not None:
            faces = []
            for box in boxes:
                face = pil.crop((int(box[0]), int(box[1]), int(box[2]), int(box[3]))).resize((160,160))
                faces.append(np.asarray(face))
            for face in faces:
                arr = (face.astype('float32') / 127.5) - 1.0
                import torch
                x = torch.from_numpy(arr.transpose(2,0,1)).unsqueeze(0)
                with torch.no_grad():
                    emb = resnet(x).cpu().numpy().reshape(-1)
                emb = emb / (np.linalg.norm(emb) + 1e-10)
                # match
                best_id = None
                best_dist = float('inf')
                for eid, db_emb in known.items():
                    d = float(np.linalg.norm(emb - db_emb))
                    if d < best_dist:
                        best_dist = d
                        best_id = eid
                if best_dist <= threshold:
                    now = time.time()
                    # throttle logging per person to once per 30s
                    if now - last_logged.get(best_id, 0) > 30:
                        emp_name = employee_names.get(best_id, 'Unknown')
                        update_daily_attendance(
                           att_col,
                           best_id,
                           emp_name,
                           best_dist
                   )

                    last_logged[best_id] = now

                    print(f"{emp_name} recognized - Distance: {best_dist:.3f}")

        cv2.imshow('Live', frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--mongo-uri', default='mongodb://localhost:27017')
    parser.add_argument('--mongo-db', default='face_attendance')
    parser.add_argument('--threshold', type=float, default=0.6)
    args = parser.parse_args()
    live(args.mongo_uri, args.mongo_db, args.threshold)
