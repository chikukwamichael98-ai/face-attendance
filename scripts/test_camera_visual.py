import cv2
import torch
from facenet_pytorch import MTCNN
import numpy as np

print("Testing camera and face detection...")
print("Press 'q' to quit, 's' to save current frame")

# Initialize
device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
mtcnn = MTCNN(keep_all=True, device=device)

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("❌ ERROR: Cannot open camera!")
    exit()

print("✅ Camera opened successfully")
print("Device:", device)

frame_count = 0
while True:
    ret, frame = cap.read()
    if not ret:
        print("❌ Failed to grab frame")
        break
    
    frame_count += 1
    
    # Detect faces every 5 frames for performance
    if frame_count % 5 == 0:
        boxes, probs = mtcnn.detect(frame)
        
        if boxes is not None:
            for box, prob in zip(boxes, probs):
                if prob > 0.9:
                    x1, y1, x2, y2 = [int(b) for b in box]
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    cv2.putText(frame, f"Face: {prob:.2f}", (x1, y1-10), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
    
    # Display info
    cv2.putText(frame, "Press 'q' to quit", (10, 30), 
               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    
    cv2.imshow('Live Face Detection Test', frame)
    
    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'):
        break
    elif key == ord('s'):
        cv2.imwrite('test_frame.jpg', frame)
        print("✅ Saved frame to test_frame.jpg")

cap.release()
cv2.destroyAllWindows()
print("Test completed!")
