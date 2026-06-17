"""Enhanced face recognition using embeddings with optimization for multiple embeddings per person."""

import cv2
import torch
import numpy as np
from facenet_pytorch import MTCNN, InceptionResnetV1
from pymongo import MongoClient
from datetime import datetime
import json
from typing import Tuple, Dict, List, Optional


class EmbeddingStore:
    """Loads employee embeddings directly from MongoDB employees collection."""
    
    def __init__(
        self,
        mongo_uri: str = 'mongodb://localhost:27017',
        mongo_db: str = 'face_attendance',
        collection_name: str = 'employees',
        embeddings_path: str = None,
    ):
        """Load embeddings from MongoDB.

        The employees collection is the single source of truth for:
          - employee_id
          - name
          - embedding
        """
        if embeddings_path is not None:
            print(
                f"⚠️ Ignoring embeddings_path={embeddings_path}; loading embeddings from MongoDB employees collection instead."
            )

        self.mongo_uri = mongo_uri
        self.mongo_db = mongo_db
        self.collection_name = collection_name

        self.client = MongoClient(self.mongo_uri)
        self.db = self.client[self.mongo_db]
        self.collection = self.db[self.collection_name]

        self.employee_names = {}
        self.person_embeddings = {}
        self.mean_embeddings = {}

        self._load_embeddings_from_mongo()

    def _load_embeddings_from_mongo(self):
        print(
            f"Loading employee embeddings from MongoDB collection '{self.collection_name}' in db '{self.mongo_db}'..."
        )

        for emp in self.collection.find({}):
            if 'embedding' not in emp:
                continue

            employee_id = emp.get('employee_id')
            name = emp.get('name')

            if employee_id is None or name is None:
                print(f"⚠️ Skipping invalid employee record: {emp}")
                continue

            name = str(name).strip()
            if not name:
                print(
                    f"⚠️ Skipping invalid name for employee_id={employee_id}: {emp.get('name')!r}"
                )
                continue

            emb = np.array(emp['embedding'], dtype=np.float32)
            if emb.ndim != 1 or emb.size != 512:
                print(
                    f"⚠️ Skipping invalid embedding for employee_id={employee_id}: shape={emb.shape}"
                )
                continue

            emb = emb / (np.linalg.norm(emb) + 1e-10)
            self.employee_names[employee_id] = name
            self.person_embeddings.setdefault(employee_id, []).append(emb)

        for employee_id, embeddings in self.person_embeddings.items():
            mean_emb = np.mean(np.stack(embeddings), axis=0)
            self.mean_embeddings[employee_id] = mean_emb / (
                np.linalg.norm(mean_emb) + 1e-10
            )

        if not self.mean_embeddings:
            print(
                "❌ No valid employee embeddings loaded. Please populate the employees collection."
            )
        else:
            print(
                f"✅ Loaded {len(self.mean_embeddings)} employee embeddings from MongoDB"
            )

    def get_person_stats(self, employee_id: str) -> Dict:
        if employee_id not in self.person_embeddings:
            return {}

        embeddings = self.person_embeddings[employee_id]
        mean_emb = self.mean_embeddings[employee_id]

        distances = []
        for emb in embeddings:
            emb_norm = emb / (np.linalg.norm(emb) + 1e-10)
            distances.append(np.linalg.norm(emb_norm - mean_emb))

        return {
            'count': len(embeddings),
            'mean_distance': float(np.mean(distances)),
            'std_distance': float(np.std(distances)),
            'max_distance': float(np.max(distances)),
            'min_distance': float(np.min(distances)),
        }

    def find_best_match(
        self, query_embedding: np.ndarray, threshold: float = 0.6
    ) -> Tuple[Optional[str], Optional[str], float]:
        """Find best matching employee for a query embedding."""
        query_embedding = query_embedding / (np.linalg.norm(query_embedding) + 1e-10)

        best_employee_id = None
        best_distance = float('inf')

        for employee_id, mean_emb in self.mean_embeddings.items():
            distance = np.linalg.norm(query_embedding - mean_emb)
            if distance < best_distance:
                best_distance = distance
                best_employee_id = employee_id

        if best_employee_id is not None and best_distance <= threshold:
            return (
                best_employee_id,
                self.employee_names.get(best_employee_id),
                best_distance,
            )

        return None, None, best_distance

    def get_all_mean_embeddings(self) -> Dict[str, np.ndarray]:
        return self.mean_embeddings.copy()


class FaceRecognizer:
    """Complete face recognition pipeline."""

    def __init__(
        self,
        mongo_uri: str = 'mongodb://localhost:27017',
        mongo_db: str = 'face_attendance',
        collection_name: str = 'employees',
        embeddings_path: str = None,
        device: str = 'cuda' if torch.cuda.is_available() else 'cpu',
        threshold: float = 0.6,
    ):
        """Initialize face recognizer.

        Args:
            mongo_uri: MongoDB connection URI
            mongo_db: MongoDB database name
            collection_name: MongoDB collection name for employees
            embeddings_path: Deprecated and ignored; embeddings are loaded from MongoDB
            device: torch device ('cuda' or 'cpu')
            threshold: Distance threshold for recognition
        """
        self.device = torch.device(device)
        self.threshold = threshold

        # Load models
        self.mtcnn = MTCNN(keep_all=True, device=self.device)
        self.facenet = InceptionResnetV1(pretrained='vggface2').eval().to(self.device)

        # Load embeddings from MongoDB employees collection
        self.store = EmbeddingStore(
            mongo_uri=mongo_uri,
            mongo_db=mongo_db,
            collection_name=collection_name,
            embeddings_path=embeddings_path,
        )

        print(f"✅ Recognizer initialized on {self.device}")
        print(f"   Loaded {len(self.store.mean_embeddings)} employees")
        for employee_id in self.store.mean_embeddings:
            stats = self.store.get_person_stats(employee_id)
            name = self.store.employee_names.get(employee_id, 'Unknown')
            print(
                f"   - {employee_id} ({name}): {stats['count']} embeddings (σ={stats['std_distance']:.4f})"
            )
    
    def extract_embedding(self, face_image: np.ndarray) -> Optional[np.ndarray]:
        """Extract embedding from face image.
        
        Args:
            face_image: BGR face image (160x160)
            
        Returns:
            512-dim embedding or None if invalid
        """
        face_rgb = cv2.cvtColor(face_image, cv2.COLOR_BGR2RGB)
        face_tensor = torch.tensor(face_rgb).permute(2, 0, 1).float().unsqueeze(0).to(self.device) / 255.0
        face_tensor = (face_tensor - 0.5) / 0.5
        
        try:
            with torch.no_grad():
                embedding = self.facenet(face_tensor).cpu().numpy()[0]
            embedding = embedding / (np.linalg.norm(embedding) + 1e-10)
            return embedding
        except Exception as e:
            print(f"❌ Error extracting embedding: {e}")
            return None
    
    def recognize_face(self, face_image: np.ndarray) -> Tuple[Optional[str], Optional[str], float, Optional[np.ndarray]]:
        """Recognize a face.
        
        Args:
            face_image: BGR face image (160x160)
            
        Returns:
            Tuple of (employee_id, name, distance, embedding)
            employee_id is None if no match found
        """
        embedding = self.extract_embedding(face_image)
        if embedding is None:
            return None, None, float('inf'), None

        employee_id, name, distance = self.store.find_best_match(
            embedding, self.threshold
        )
        return employee_id, name, distance, embedding
    
    def detect_faces(self, frame: np.ndarray) -> Optional[Tuple[np.ndarray, np.ndarray]]:
        """Detect faces in frame.
        
        Args:
            frame: BGR frame from camera
            
        Returns:
            Tuple of (boxes, probabilities) or None if no faces
        """
        try:
            boxes, probs = self.mtcnn.detect(frame)
            return boxes, probs
        except Exception as e:
            print(f"❌ Error detecting faces: {e}")
            return None
    
    def get_embedding_stats(self, person: str) -> Dict:
        """Get embedding statistics for a person."""
        return self.store.get_person_stats(person)


class AttendanceLogger:
    """Logs attendance to MongoDB."""
    
    def __init__(self, 
                 mongo_uri: str = 'mongodb://localhost:27017',
                 mongo_db: str = 'face_attendance',
                 throttle_seconds: int = 30):
        """Initialize attendance logger.
        
        Args:
            mongo_uri: MongoDB connection URI
            mongo_db: Database name
            throttle_seconds: Throttle attendance logging to once per N seconds per person
        """
        self.throttle_seconds = throttle_seconds
        self.last_logged = {}
        
        try:
            self.client = MongoClient(mongo_uri)
            self.db = self.client[mongo_db]
            self.attendance_col = self.db['attendance']
            print(f"✅ Connected to MongoDB: {mongo_db}")
        except Exception as e:
            print(f"❌ Failed to connect to MongoDB: {e}")
            self.db = None
    
    def log_attendance(self, person: str, distance: float, camera_id: str = 'default') -> Tuple[bool, str]:
        """Log attendance for a recognized person.
        
        Args:
            person: Person name
            distance: Recognition distance
            camera_id: Camera identifier
            
        Returns:
            Tuple of (logged, status_message)
        """
        if self.db is None:
            return False, "MongoDB not available"
        
        now = datetime.utcnow()
        
        # Check throttling
        if person in self.last_logged:
            elapsed = (now - self.last_logged[person]).total_seconds()
            if elapsed < self.throttle_seconds:
                return False, f"throttled ({elapsed:.0f}s)"
        
        # Determine check-in/check-out
        last_record = self.attendance_col.find_one(
            {"person": person},
            sort=[("timestamp", -1)]
        )
        
        if not last_record or last_record.get("status") == "check-out":
            status = "check-in"
        else:
            status = "check-out"
        
        # Log to MongoDB
        self.attendance_col.insert_one({
            "person": person,
            "timestamp": now,
            "camera_id": camera_id,
            "status": status,
            "distance": float(distance)
        })
        
        self.last_logged[person] = now
        return True, status


def main():
    """Example usage of face recognition system."""
    # Initialize recognizer
    recognizer = FaceRecognizer(threshold=0.6)
    logger = AttendanceLogger()
    
    # Open camera
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ Cannot open camera")
        return
    
    print("\n✅ Camera opened. Press 'q' to quit\n")
    
    frame_count = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        frame_count += 1
        display = frame.copy()
        
        # Detect faces every 3 frames
        if frame_count % 3 == 0:
            detections = recognizer.detect_faces(frame)
            if detections is not None:
                boxes, probs = detections
                
                if boxes is not None:
                    for box, prob in zip(boxes, probs):
                        if prob > 0.9:
                            x1, y1, x2, y2 = [int(b) for b in box]
                            
                            # Crop and recognize
                            h, w = frame.shape[:2]
                            x1 = max(0, x1)
                            y1 = max(0, y1)
                            x2 = min(w, x2)
                            y2 = min(h, y2)
                            
                            if x2 > x1 and y2 > y1:
                                face = frame[y1:y2, x1:x2]
                                face_resized = cv2.resize(face, (160, 160))
                                
                                employee_id, name, distance, embedding = recognizer.recognize_face(face_resized)
                                
                                if employee_id:
                                    logged, status = logger.log_attendance(employee_id, distance)
                                    color = (0, 255, 0)
                                    label = f"{name or employee_id} ({distance:.3f})"
                                    if logged:
                                        print(
                                            f"✅ {name or employee_id} - {status.upper()} - Distance: {distance:.4f}"
                                        )
                                else:
                                    color = (0, 255, 255)
                                    label = f"Unknown ({distance:.3f})"
                                
                                cv2.rectangle(display, (x1, y1), (x2, y2), color, 2)
                                cv2.putText(display, label, (x1, y1 - 10),
                                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        
        # Show frame
        cv2.putText(display, f"Frame: {frame_count} | Threshold: {recognizer.threshold}",
                   (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.imshow('Face Recognition', display)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    cap.release()
    cv2.destroyAllWindows()


if __name__ == '__main__':
    main()
