from fastapi import APIRouter, File, UploadFile, HTTPException
import numpy as np
import torch
from app.db import employees_collection, attendance_collection
from io import BytesIO
from PIL import Image
from facenet_pytorch import InceptionResnetV1, MTCNN
from datetime import datetime
import os

# duplicate prevention interval
DUPLICATE_INTERVAL_SECONDS = int(os.environ.get('DUPLICATE_INTERVAL_SECONDS', '30'))

router = APIRouter(prefix="/recognize", tags=["recognize"])

# lightweight in-process detector/recognizer for small deployments
_mtcnn = MTCNN(keep_all=True)
_resnet = InceptionResnetV1(pretrained='vggface2').eval()


def _get_embeddings_from_image_bytes(data: bytes):
    img = Image.open(BytesIO(data)).convert('RGB')
    boxes, _ = _mtcnn.detect(img)
    if boxes is None:
        return []
    faces = []
    for box in boxes:
        face = img.crop((int(box[0]), int(box[1]), int(box[2]), int(box[3]))).resize((160,160))
        faces.append(np.asarray(face))
    # normalize
    embeddings = []
    for face in faces:
        arr = (face.astype('float32') / 127.5) - 1.0
        x = torch.from_numpy(arr.transpose(2,0,1)).unsqueeze(0)
        with torch.no_grad():
            emb = _resnet(x).cpu().numpy().reshape(-1)
        embeddings.append(emb / (np.linalg.norm(emb) + 1e-10))
    return embeddings


@router.post("/image")
async def recognize_image(file: UploadFile = File(...), threshold: float = 0.6):
    data = await file.read()
    embeddings = _get_embeddings_from_image_bytes(data)
    if len(embeddings) == 0:
        raise HTTPException(status_code=404, detail='No faces detected')
    # load known embeddings keyed by `employee_id`
    col = employees_collection()
    cursor = col.find({}, {"embedding": 1, "name": 1, "employee_id": 1})
    known = {}
    async for d in cursor:
        if d.get('embedding'):
            key = d.get('employee_id') or str(d.get('_id'))
            known[key] = np.array(d['embedding'], dtype=np.float32)
            print(f"DEBUG: loaded employee_id={key} name={d.get('name')} emb_len={len(d['embedding'])}")

    results = []
    for emb in embeddings:
        best_id = None
        best_dist = float('inf')
        for eid, db_emb in known.items():
            d = float(np.linalg.norm(emb - db_emb))
            if d < best_dist:
                best_dist = d
                best_id = eid
        if best_dist <= threshold:
            print(f"DEBUG: matched employee_id={best_id} best_dist={best_dist:.6f} threshold={threshold}")
            doc = await col.find_one({"employee_id": best_id}, {"name": 1})
            name = doc.get('name') if doc else best_id
            # determine status (toggle) and prevent duplicates
            att_col = attendance_collection()
            rec_ts = datetime.utcnow()
            last = await att_col.find_one({"employee_id": best_id}, sort=[("timestamp", -1)])
            if last and last.get("status") == "check-in":
                last_ts = last.get("timestamp")
                if last_ts and (rec_ts - last_ts).total_seconds() < DUPLICATE_INTERVAL_SECONDS:
                    # skip duplicate
                    results.append({"employee_id": best_id, "name": name, "distance": best_dist})
                    continue
                status = "check-out"
            else:
                status = "check-in"

            await att_col.insert_one({"employee_id": best_id, "employee_name": name, "timestamp": rec_ts, "status": status, "confidence": float(1.0 - best_dist)})
            results.append({"employee_id": best_id, "name": name, "distance": best_dist})
        else:
            results.append({"employee_id": None, "name": "Unknown", "distance": best_dist})
    return {"faces": results}
