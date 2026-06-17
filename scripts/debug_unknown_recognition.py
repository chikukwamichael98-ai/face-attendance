"""Debug why Michael is showing as UNKNOWN."""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import json
import numpy as np
import cv2
from facenet_pytorch import MTCNN, InceptionResnetV1
import torch

print("\n" + "="*70)
print("DEBUGGING: Why is Michael Showing as UNKNOWN?")
print("="*70)

# Load stored embeddings
print("\n[1] Loading stored Michael embeddings from JSON...")
with open('runs/facenet/embeddings.json') as f:
    data = json.load(f)

michael_stored = [np.array(e['embedding']) for e in data['embeddings'] if e['person'] == 'michael']
michael_stored_norm = np.array([e / np.linalg.norm(e) for e in michael_stored])
michael_mean = np.mean(michael_stored_norm, axis=0)
michael_mean = michael_mean / np.linalg.norm(michael_mean)

print(f"OK - Loaded {len(michael_stored)} Michael embeddings")

# Test with first Michael embedding
print("\n[2] Testing embedding comparison...")
test_embedding = michael_stored[0]
test_embedding_norm = test_embedding / np.linalg.norm(test_embedding)

dist = np.linalg.norm(test_embedding_norm - michael_mean)
print(f"Distance from stored embedding to Michael mean: {dist:.4f}")
print(f"Threshold: 1.30")
print(f"Would recognize: {'YES' if dist <= 1.30 else 'NO'}")

# Now test the actual recognition module
print("\n[3] Testing FaceRecognizer module...")
try:
    from utils.face_recognition import FaceRecognizer
    
    recognizer = FaceRecognizer(
        embeddings_path='runs/facenet/embeddings.json',
        threshold=1.30
    )
    print("OK - FaceRecognizer initialized")
    
    # Extract embedding from stored embedding
    query_emb = michael_stored[0] / np.linalg.norm(michael_stored[0])
    person, distance, embedding = recognizer.recognize_face(None)  # This won't work, need a face image
    
except Exception as e:
    print(f"Note: Can't test live embedding without face image")

# Check the comparison logic
print("\n[4] Checking distance calculations...")
print(f"Stored embeddings mean from JSON:")
print(f"  - First embedding distance to mean: {np.linalg.norm(michael_stored_norm[0] - michael_mean):.4f}")
print(f"  - Min distance to mean: {np.min([np.linalg.norm(e - michael_mean) for e in michael_stored_norm]):.4f}")
print(f"  - Max distance to mean: {np.max([np.linalg.norm(e - michael_mean) for e in michael_stored_norm]):.4f}")

# Check if maybe the issue is with how embeddings are extracted from camera
print("\n[5] Possible causes of UNKNOWN:")
print("  A. Extracted embeddings use different preprocessing than stored")
print("  B. Threshold value not being applied correctly")
print("  C. Embedding normalization mismatch")
print("  D. Face detection/cropping not giving clean faces")
print("  E. MongoDB embeddings are different from JSON")

# Let's check MongoDB
print("\n[6] Checking MongoDB for comparison...")
try:
    from pymongo import MongoClient
    import os
    from dotenv import load_dotenv
    
    load_dotenv('.env')
    mongo_uri = os.getenv('MONGO_URI', 'mongodb://localhost:27017')
    mongo_db = os.getenv('MONGO_DB', 'face_attendance')
    
    client = MongoClient(mongo_uri, serverSelectionTimeoutMS=2000)
    db = client[mongo_db]
    employees = db['employees']
    
    michael_doc = employees.find_one({'name': 'michael'})
    if michael_doc and 'embedding' in michael_doc:
        mongo_emb = np.array(michael_doc['embedding'])
        mongo_emb_norm = mongo_emb / np.linalg.norm(mongo_emb)
        
        # Compare mongo embedding with stored mean
        dist_to_mongo = np.linalg.norm(michael_mean - mongo_emb_norm)
        print(f"OK - Found Michael in MongoDB")
        print(f"    Distance between JSON mean and MongoDB embedding: {dist_to_mongo:.4f}")
        
        if dist_to_mongo > 0.5:
            print(f"    WARNING: Embeddings are VERY different!")
            print(f"    This could be the issue!")
    else:
        print("WARNING - Michael not found in MongoDB or no embedding")
        
except Exception as e:
    print(f"Could not connect to MongoDB: {e}")
    print("(This might be OK if MongoDB is not running)")

print("\n" + "="*70)
print("RECOMMENDATIONS:")
print("="*70)
print("""
If showing UNKNOWN:
1. Check embedding preprocessing in FaceRecognizer.extract_embedding()
2. Verify threshold is actually 1.30 in the script
3. Compare preprocessing between stored embeddings and live extraction
4. Check if MongoDB has different embeddings than JSON file
5. Try lower threshold temporarily: --threshold 1.5

If MongoDB embeddings are different:
  - Use: python scripts/save_embeddings_to_mongo.py
  - This will sync MongoDB with JSON file
""")

print("="*70 + "\n")
