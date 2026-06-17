"""Debug script to diagnose Michael recognition issues."""

import sys
import os

# Add face-attendance directory to path
face_attendance_dir = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, face_attendance_dir)

import json
import numpy as np

print("="*70)
print("MICHAEL RECOGNITION DIAGNOSIS")
print("="*70)

# Check 1: Load embeddings
print("\n[CHECK 1] Loading embeddings...")
embeddings_path = 'face-attendance/runs/facenet/embeddings.json'
try:
    with open(embeddings_path, 'r') as f:
        data = json.load(f)
    print(f"  OK - Loaded {embeddings_path}")
    print(f"     Class mapping: {data['class_to_idx']}")
    print(f"     Total embeddings: {len(data['embeddings'])}")
except Exception as e:
    print(f"  ERROR - Failed to load embeddings: {e}")
    sys.exit(1)

# Check 2: Extract Michael embeddings
print("\n[CHECK 2] Extracting Michael embeddings...")
michael_embeds = [np.array(e['embedding']) for e in data['embeddings'] if e['person'] == 'michael']
witness_embeds = [np.array(e['embedding']) for e in data['embeddings'] if e['person'] == 'witness']
print(f"  Michael embeddings: {len(michael_embeds)}")
print(f"  Witness embeddings: {len(witness_embeds)}")
print(f"  Embedding dimension: {len(michael_embeds[0])}")

# Check 3: Compute means
print("\n[CHECK 3] Computing mean embeddings...")
michael_mean = np.mean(np.stack(michael_embeds), axis=0)
michael_mean = michael_mean / np.linalg.norm(michael_mean)

witness_mean = np.mean(np.stack(witness_embeds), axis=0)
witness_mean = witness_mean / np.linalg.norm(witness_mean)

print(f"  Michael mean embedding computed")
print(f"  Witness mean embedding computed")

# Check 4: Test with Michael embeddings
print("\n[CHECK 4] Testing distance calculations...")
test_distances = []
for i, emb in enumerate(michael_embeds[:5]):
    emb_norm = emb / np.linalg.norm(emb)
    dist = np.linalg.norm(emb_norm - michael_mean)
    test_distances.append(dist)
    print(f"  Michael embedding #{i}: distance to michael_mean = {dist:.4f}")

print(f"\n  Distance stats for Michael embeddings:")
michael_norm = np.array([e / np.linalg.norm(e) for e in michael_embeds])
all_distances = [np.linalg.norm(e - michael_mean) for e in michael_norm]
print(f"    Min: {np.min(all_distances):.4f}")
print(f"    Max: {np.max(all_distances):.4f}")
print(f"    Mean: {np.mean(all_distances):.4f}")
print(f"    95th percentile: {np.percentile(all_distances, 95):.4f}")

# Check 5: Separability
print("\n[CHECK 5] Testing Michael vs Witness separation...")
michael_to_witness = []
for emb in michael_norm:
    dist = np.linalg.norm(emb - witness_mean)
    michael_to_witness.append(dist)

print(f"  Michael to Witness mean distance:")
print(f"    Min: {np.min(michael_to_witness):.4f}")
print(f"    Max: {np.max(michael_to_witness):.4f}")
print(f"    Mean: {np.mean(michael_to_witness):.4f}")

# Check 6: Threshold recommendations
print("\n[CHECK 6] Threshold analysis...")
recommended_conservative = np.percentile(all_distances, 95)
recommended_balanced = (recommended_conservative + np.min(michael_to_witness)) / 2
recommended_aggressive = np.min(michael_to_witness) * 0.9

print(f"  Conservative threshold: {recommended_conservative:.4f}")
print(f"  Balanced threshold: {recommended_balanced:.4f}")
print(f"  Aggressive threshold: {recommended_aggressive:.4f}")

# Check 7: Simulate recognition
print("\n[CHECK 7] Testing recognition logic...")
print("\n  Scenario 1: Query is Michael's 1st embedding")
query = michael_embeds[0] / np.linalg.norm(michael_embeds[0])
dist_to_michael = np.linalg.norm(query - michael_mean)
dist_to_witness = np.linalg.norm(query - witness_mean)
print(f"    Distance to Michael mean: {dist_to_michael:.4f}")
print(f"    Distance to Witness mean: {dist_to_witness:.4f}")
print(f"    At threshold 1.33: {'✅ Recognized' if dist_to_michael <= 1.33 else '❌ Not recognized'}")

print("\n  Scenario 2: Query is Witness's 1st embedding")
query = witness_embeds[0] / np.linalg.norm(witness_embeds[0])
dist_to_michael = np.linalg.norm(query - michael_mean)
dist_to_witness = np.linalg.norm(query - witness_mean)
print(f"    Distance to Michael mean: {dist_to_michael:.4f}")
print(f"    Distance to Witness mean: {dist_to_witness:.4f}")
print(f"    At threshold 1.33: {'✅ Recognized as Michael' if dist_to_michael <= 1.33 else '❌ Not recognized'}")

# Check 8: Verify module import
print("\n[CHECK 8] Testing module import...")
try:
    from utils.face_recognition import FaceRecognizer, EmbeddingStore
    print(f"  ✅ Successfully imported FaceRecognizer")
    
    # Try to load with FaceRecognizer
    print(f"\n  Trying to instantiate FaceRecognizer...")
    store = EmbeddingStore('face-attendance/runs/facenet/embeddings.json')
    print(f"  ✅ EmbeddingStore loaded")
    print(f"     Persons: {list(store.mean_embeddings.keys())}")
    
    # Test recognition
    michael_test = michael_embeds[10] / np.linalg.norm(michael_embeds[10])
    matched, dist = store.find_best_match(michael_test, threshold=1.33)
    print(f"\n  Testing store.find_best_match():")
    print(f"    Query embedding vs Michael embedding #10")
    print(f"    Matched: {matched}")
    print(f"    Distance: {dist:.4f}")
    
except ImportError as e:
    print(f"  ❌ Failed to import: {e}")
except Exception as e:
    print(f"  ❌ Error testing module: {e}")

print("\n" + "="*70)
print("DIAGNOSIS COMPLETE")
print("="*70)
