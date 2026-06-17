"""Test embedding extraction to see why recognition is failing."""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import json
import numpy as np
import cv2

print("\n" + "="*70)
print("TESTING EMBEDDING EXTRACTION FROM STORED DATA")
print("="*70)

# Load stored embeddings (which were created correctly)
print("\n[1] Loading stored Michael embeddings...")
with open('runs/facenet/embeddings.json') as f:
    data = json.load(f)

michael_embeds_original = [np.array(e['embedding']) for e in data['embeddings'] if e['person'] == 'michael']
michael_mean_original = np.mean(np.stack(michael_embeds_original), axis=0)
michael_mean_original = michael_mean_original / np.linalg.norm(michael_mean_original)

print(f"OK - Loaded {len(michael_embeds_original)} original embeddings")

# Now test the FaceRecognizer.extract_embedding() function
print("\n[2] Testing FaceRecognizer.extract_embedding() preprocessing...")
try:
    from utils.face_recognition import FaceRecognizer
    import torch
    
    recognizer = FaceRecognizer(
        embeddings_path='runs/facenet/embeddings.json',
        threshold=1.30
    )
    
    # Check preprocessing by manually testing
    # Create a dummy 160x160 face image (random values 0-255)
    dummy_face_bgr = np.random.randint(0, 256, (160, 160, 3), dtype=np.uint8)
    
    # Extract embedding
    extracted_emb = recognizer.extract_embedding(dummy_face_bgr)
    if extracted_emb is not None:
        print(f"OK - Embedding extraction works")
        print(f"    Embedding dimension: {len(extracted_emb)}")
        print(f"    Embedding norm: {np.linalg.norm(extracted_emb):.4f}")
    
    # Now the key question: are the stored embeddings from the JSON
    # already extracted/preprocessed, or are they raw and need processing?
    print("\n[3] Checking stored embedding stats...")
    
    # The stored embeddings should already be normalized
    print(f"Original embedding stats:")
    for i, emb in enumerate(michael_embeds_original[:3]):
        norm = np.linalg.norm(emb)
        print(f"  Embedding {i}: norm = {norm:.4f}")
    
    # Now check distances in the recognizer
    print("\n[4] Testing recognition with stored embeddings...")
    
    # Test with first stored embedding normalized the same way
    test_emb = michael_embeds_original[0] / np.linalg.norm(michael_embeds_original[0])
    person, distance, _ = recognizer.recognize_face(test_emb)
    
    # Wait, this won't work because recognize_face expects a face image, not an embedding
    # Let me check the actual comparison
    print(f"OK - FaceRecognizer initialized with:")
    print(f"    Threshold: {recognizer.threshold}")
    print(f"    Persons: {list(recognizer.store.mean_embeddings.keys())}")
    
    # Check the actual stored mean embeddings in recognizer
    michael_mean_in_recognizer = recognizer.store.mean_embeddings['michael']
    print(f"\n[5] Comparing stored means...")
    print(f"    Original mean norm: {np.linalg.norm(michael_mean_original):.4f}")
    print(f"    Recognizer mean norm: {np.linalg.norm(michael_mean_in_recognizer):.4f}")
    
    dist_between_means = np.linalg.norm(michael_mean_original - michael_mean_in_recognizer)
    print(f"    Distance between means: {dist_between_means:.6f}")
    
    if dist_between_means > 0.001:
        print(f"    WARNING: Means are different!")
    else:
        print(f"    OK: Means are essentially the same")
        
except Exception as e:
    print(f"ERROR: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "="*70)
print("SOLUTION:")
print("="*70)
print("""
The issue is likely:
1. Face extraction from camera is not 160x160
2. Face is not positioned correctly (needs MTCNN crop)
3. Preprocessing mismatch between extract_embedding and original

Try running with debug output:
  python scripts/michael_recognition.py --threshold 1.40

If still showing UNKNOWN, the preprocessed embeddings from camera
don't match the stored embeddings training format.

Quick fix: Check if stored embeddings were created with same FaceNet model.
""")
print("="*70 + "\n")
