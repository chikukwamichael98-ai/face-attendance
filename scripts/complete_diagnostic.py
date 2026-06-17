"""Complete diagnostic to find why Michael recognition fails."""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import json
import numpy as np

print("\n" + "="*70)
print("COMPLETE RECOGNITION DIAGNOSTIC")
print("="*70)

# Load embeddings
with open('runs/facenet/embeddings.json') as f:
    data = json.load(f)

michael_embeds = [np.array(e['embedding']) for e in data['embeddings'] if e['person'] == 'michael']
witness_embeds = [np.array(e['embedding']) for e in data['embeddings'] if e['person'] == 'witness']

# Normalize and compute means
michael_norm = np.array([e / np.linalg.norm(e) for e in michael_embeds])
michael_mean = np.mean(michael_norm, axis=0)
michael_mean = michael_mean / np.linalg.norm(michael_mean)

witness_norm = np.array([e / np.linalg.norm(e) for e in witness_embeds])
witness_mean = np.mean(witness_norm, axis=0)
witness_mean = witness_mean / np.linalg.norm(witness_mean)

print("\n[ANALYSIS 1] Embedding distribution")
print("-" * 70)

# Check all Michael distances to mean
michael_distances = [np.linalg.norm(e - michael_mean) for e in michael_norm]
print(f"Michael distances to Michael mean:")
print(f"  Min: {np.min(michael_distances):.4f}")
print(f"  Max: {np.max(michael_distances):.4f}")
print(f"  Mean: {np.mean(michael_distances):.4f}")
print(f"  Std: {np.std(michael_distances):.4f}")

# Count how many would be recognized at different thresholds
thresholds = [1.15, 1.20, 1.25, 1.30, 1.35, 1.40, 1.50]
print(f"\nRecognition coverage by threshold:")
for threshold in thresholds:
    count = sum(1 for d in michael_distances if d <= threshold)
    pct = (count / len(michael_distances)) * 100
    current = "[CURRENT]" if threshold == 1.30 else ""
    print(f"  {threshold: .2f}: {count:2d}/{len(michael_distances)} ({pct:5.1f}%) {current}")

# Test what happens with extracted embeddings
print("\n[ANALYSIS 2] Expected recognition scenario")
print("-" * 70)

# Simulate: if a camera-extracted embedding is actually a Michael embedding but preprocessed wrong
test_scenarios = [
    ("Exact Michael embedding (best case)", michael_norm[0]),
    ("Michael mean embedding", michael_mean),
    ("Random Michael embedding", michael_norm[25]),
    ("Worst Michael embedding (farthest)", michael_norm[np.argmax(michael_distances)]),
]

for scenario_name, test_emb in test_scenarios:
    dist_to_michael = np.linalg.norm(test_emb - michael_mean)
    dist_to_witness = np.linalg.norm(test_emb - witness_mean)
    
    would_recognize = dist_to_michael <= 1.30
    status = "YES" if would_recognize else "NO"
    
    print(f"\n{scenario_name}:")
    print(f"  Distance to Michael: {dist_to_michael:.4f}")
    print(f"  Distance to Witness: {dist_to_witness:.4f}")
    print(f"  Would recognize at 1.30: {status}")

print("\n[ANALYSIS 3] Potential issues")
print("-" * 70)

print("""
IF YOU'RE SEEING "UNKNOWN":

1. PREPROCESSING MISMATCH (Most likely)
   - Camera-extracted embeddings don't match JSON embeddings
   - Solution: Try increasing threshold to 1.40-1.50
   - This suggests camera preprocessing is different from training

2. FACE DETECTION NOT WORKING
   - MTCNN not detecting faces properly
   - Face crop is wrong size/quality
   - Solution: Check with 'c' key to capture frames

3. EMBEDDING MODEL DIFFERENT
   - Different FaceNet weights used
   - Solution: Verify using same 'vggface2' pretrained model

4. NORMALIZATION ISSUE
   - Embedding vectors not normalized same way
   - Solution: Check EmbeddingStore normalization
""")

print("\n[RECOMMENDATIONS]")
print("-" * 70)
print("""
1. First try: Increase threshold to 1.50 temporarily
   python scripts/michael_recognition.py --threshold 1.50

2. If that works: The issue is preprocessing mismatch
   - Keep threshold at 1.40-1.45 for live use

3. If still UNKNOWN: 
   - Capture a frame with 'c' key
   - Check the face crop quality
   - Verify MTCNN is working properly

4. Debug with: python scripts/debug_unknown_recognition.py
""")

print("\n" + "="*70 + "\n")
