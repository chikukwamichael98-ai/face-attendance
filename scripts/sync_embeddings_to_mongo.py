"""Sync Michael's embeddings from JSON to MongoDB employees collection."""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import json
import numpy as np
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv('.env')

print("\n" + "="*70)
print("SYNCING MICHAEL'S EMBEDDINGS TO MONGODB")
print("="*70)

# Load embeddings from JSON
print("\n[1] Loading embeddings from JSON...")
with open('runs/facenet/embeddings.json') as f:
    data = json.load(f)

michael_embeds = [np.array(e['embedding']) for e in data['embeddings'] if e['person'] == 'michael']
witness_embeds = [np.array(e['embedding']) for e in data['embeddings'] if e['person'] == 'witness']

print(f"OK - Loaded {len(michael_embeds)} Michael embeddings")
print(f"OK - Loaded {len(witness_embeds)} Witness embeddings")

# Compute mean embeddings
print("\n[2] Computing mean embeddings...")
michael_mean = np.mean(np.stack(michael_embeds), axis=0)
michael_mean = michael_mean / np.linalg.norm(michael_mean)

witness_mean = np.mean(np.stack(witness_embeds), axis=0)
witness_mean = witness_mean / np.linalg.norm(witness_mean)

print(f"OK - Computed Michael mean embedding")
print(f"OK - Computed Witness mean embedding")

# Connect to MongoDB
print("\n[3] Connecting to MongoDB...")
mongo_uri = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
mongo_db = os.getenv('MONGO_DB', 'face_attendance')

try:
    client = MongoClient(mongo_uri, serverSelectionTimeoutMS=2000)
    # Force connection attempt
    client.admin.command('ping')
    db = client[mongo_db]
    employees_col = db['employees']
    print(f"OK - Connected to {mongo_db}")
except Exception as e:
    print(f"ERROR - Failed to connect to MongoDB: {e}")
    print("Make sure MongoDB is running")
    sys.exit(1)

# Update/insert Michael and Witness
print("\n[4] Updating employees collection...")

michael_doc = {
    '_id': 'michael',
    'employee_id': 'michael',
    'name': 'michael',
    'embedding': michael_mean.tolist(),
    'embedding_count': len(michael_embeds),
    'department': 'AI & Machine Vision',
    'status': 'active'
}

witness_doc = {
    '_id': 'witness',
    'employee_id': 'witness',
    'name': 'witness',
    'embedding': witness_mean.tolist(),
    'embedding_count': len(witness_embeds),
    'department': 'AI & Machine Vision',
    'status': 'active'
}

result_michael = employees_col.replace_one({'_id': 'michael'}, michael_doc, upsert=True)
result_witness = employees_col.replace_one({'_id': 'witness'}, witness_doc, upsert=True)

print(f"OK - Upserted Michael (matched: {result_michael.matched_count}, modified: {result_michael.modified_count}, upserted: {result_michael.upserted_id})")
print(f"OK - Upserted Witness (matched: {result_witness.matched_count}, modified: {result_witness.modified_count}, upserted: {result_witness.upserted_id})")

# Verify
print("\n[5] Verifying...")
employees_col.create_index('name')
michael_check = employees_col.find_one({'_id': 'michael'})
if michael_check and 'embedding' in michael_check:
    emb = np.array(michael_check['embedding'])
    print(f"OK - Michael found in MongoDB")
    print(f"    Embedding dimension: {len(emb)}")
    print(f"    Embedding count stored: {michael_check.get('embedding_count')}")
else:
    print("ERROR - Michael not found or no embedding")

print("\n" + "="*70)
print("SYNC COMPLETE!")
print("="*70)
print("""
Michael's embeddings are now in MongoDB employees collection.
The live_detect_recognize.py script should now recognize Michael.

To test:
  python scripts/live_detect_recognize.py
""")
print("="*70 + "\n")
