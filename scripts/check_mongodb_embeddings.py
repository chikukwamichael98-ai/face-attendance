"""Check what embeddings are stored in MongoDB."""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from pymongo import MongoClient
import os
from dotenv import load_dotenv

load_dotenv('face-attendance/.env')

mongo_uri = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
mongo_db = os.getenv('MONGO_DB', 'face_attendance')

print("="*70)
print("CHECKING EMBEDDINGS IN MONGODB")
print("="*70)

client = MongoClient(mongo_uri)
db = client[mongo_db]
employees_col = db['employees']

print(f"\nConnected to: {mongo_uri}/{mongo_db}")
print(f"Employees collection: {employees_col.count_documents({})}")

print("\nEmployees with embeddings:")
for emp in employees_col.find({}):
    has_embedding = 'embedding' in emp
    if has_embedding:
        emb_dim = len(emp['embedding'])
        print(f"  - {emp.get('_id', 'N/A')}: {emp.get('name', 'N/A')} (embedding dim: {emb_dim})")
    else:
        print(f"  - {emp.get('_id', 'N/A')}: {emp.get('name', 'N/A')} (NO EMBEDDING)")

print("\n" + "="*70)
