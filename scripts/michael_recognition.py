"""Real-time face recognition focused on Michael using embeddings."""

import sys
import os

# Add face-attendance directory to path
face_attendance_dir = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, face_attendance_dir)

import cv2
import torch
import numpy as np
from facenet_pytorch import MTCNN, InceptionResnetV1
from datetime import datetime
import argparse

from utils.face_recognition import FaceRecognizer, AttendanceLogger


def main():
    parser = argparse.ArgumentParser(description='Real-time face recognition for Michael')
    parser.add_argument('--threshold', type=float, default=1.40, help='Recognition threshold (1.40 = 100% coverage)')
    parser.add_argument('--skip-frames', type=int, default=3, help='Skip N frames between detection')
    parser.add_argument('--mongo-uri', default='mongodb://localhost:27017')
    parser.add_argument('--mongo-db', default='face_attendance')
    parser.add_argument('--mongo-collection', default='employees')
    
    args = parser.parse_args()
    
    print("\n" + "="*70)
    print("FACE RECOGNITION SYSTEM - Michael Focus")
    print("="*70)
    
    # Initialize
    recognizer = FaceRecognizer(
        mongo_uri=args.mongo_uri,
        mongo_db=args.mongo_db,
        collection_name=args.mongo_collection,
        threshold=args.threshold
    )
    logger = AttendanceLogger(
        mongo_uri=args.mongo_uri,
        mongo_db=args.mongo_db
    )
    
    # Print Michael stats
    print("\n📊 Michael's Embedding Profile:")
    michael_stats = recognizer.store.get_person_stats('michael')
    print(f"   Embeddings: {michael_stats['count']}")
    print(f"   Std Dev: {michael_stats['std_distance']:.4f}")
    print(f"   Recognition threshold: {args.threshold}")
    
    # Open camera
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("\n❌ ERROR: Cannot open camera!")
        return
    
    print("\n✅ Camera opened")
    print("   Press 'q' to quit")
    print("   Press 'c' to capture/save frame")
    print("   Press 't' to adjust threshold\n")
    
    frame_count = 0
    michael_count = 0
    unknown_count = 0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            print("❌ Failed to read frame")
            break
        
        frame_count += 1
        display = frame.copy()
        
        # Detect every N frames
        if frame_count % args.skip_frames == 0:
            detections = recognizer.detect_faces(frame)
            if detections is not None:
                boxes, probs = detections
                
                if boxes is not None:
                    for box, prob in zip(boxes, probs):
                        if prob > 0.9:
                            x1, y1, x2, y2 = [int(b) for b in box]
                            
                            # Add padding
                            h, w = frame.shape[:2]
                            x1 = max(0, x1 - 10)
                            y1 = max(0, y1 - 10)
                            x2 = min(w, x2 + 10)
                            y2 = min(h, y2 + 10)
                            
                            if x2 > x1 and y2 > y1:
                                face = frame[y1:y2, x1:x2]
                                face_resized = cv2.resize(face, (160, 160))
                                
                                employee_id, name, distance, embedding = recognizer.recognize_face(face_resized)
                                
                                if employee_id == 'michael':
                                    color = (0, 255, 0)  # Green for Michael
                                    label = f"MICHAEL ({distance:.3f})"
                                    michael_count += 1
                                    logged, status = logger.log_attendance(employee_id, distance)
                                    if logged:
                                        print(f"[OK] {datetime.now().strftime('%H:%M:%S')} - "
                                              f"MICHAEL {status.upper()} (distance: {distance:.4f})")
                                elif employee_id is not None:
                                    color = (0, 200, 255)  # Orange for other people
                                    label = f"{(name or employee_id).upper()} ({distance:.3f})"
                                    logged, status = logger.log_attendance(employee_id, distance)
                                else:
                                    color = (0, 0, 255)  # Red for unknown
                                    label = f"UNKNOWN ({distance:.3f})"
                                    unknown_count += 1
                                    # Debug: Show why it's unknown
                                    if embedding is not None:
                                        # Check distances to both mean embeddings
                                        michael_mean = recognizer.store.mean_embeddings.get('michael')
                                        witness_mean = recognizer.store.mean_embeddings.get('witness')
                                        if michael_mean is not None and witness_mean is not None:
                                            dist_to_michael = np.linalg.norm(embedding - michael_mean)
                                            dist_to_witness = np.linalg.norm(embedding - witness_mean)
                                            if frame_count % 30 == 0:  # Print every 30 frames
                                                print(f"[DEBUG] Unknown face: michael_dist={dist_to_michael:.4f}, witness_dist={dist_to_witness:.4f}, threshold={args.threshold:.2f}")
                                
                                cv2.rectangle(display, (x1, y1), (x2, y2), color, 2)
                                cv2.putText(display, label, (x1, y1 - 10),
                                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        
        # Display info
        h, w = display.shape[:2]
        cv2.putText(display, f"Frames: {frame_count} | Michael: {michael_count} | Unknown: {unknown_count}",
                   (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.putText(display, f"Threshold: {args.threshold:.2f}",
                   (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.putText(display, "Press 'q'=quit | 'c'=capture | 't'=threshold",
                   (10, h - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        cv2.imshow('Michael Recognition', display)
        
        # Handle keyboard
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('c'):
            filename = f'michael_capture_{datetime.now().strftime("%Y%m%d_%H%M%S")}.jpg'
            cv2.imwrite(filename, frame)
            print(f"📸 Saved: {filename}")
        elif key == ord('t'):
            print("Enter new threshold (current: {:.2f}): ".format(args.threshold), end='')
            try:
                new_threshold = float(input())
                args.threshold = new_threshold
                recognizer.threshold = new_threshold
                print(f"✅ Threshold updated to {new_threshold:.2f}")
            except ValueError:
                print("❌ Invalid input")
    
    cap.release()
    cv2.destroyAllWindows()
    
    print("\n" + "="*70)
    print(f"Session Summary:")
    print(f"  Total frames processed: {frame_count}")
    print(f"  Michael detected: {michael_count}")
    print(f"  Unknown detected: {unknown_count}")
    print("="*70 + "\n")


if __name__ == '__main__':
    main()
