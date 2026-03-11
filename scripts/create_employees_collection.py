"""Create employees collection with aggregated embeddings for Michael and Witness.

This script creates the main employees collection where each employee has ONE
record with their average/representative embedding for face recognition.

Usage:
  python scripts/create_employees_collection.py
"""
import os
import sys
import numpy as np
from datetime import datetime
from pymongo import MongoClient
from dotenv import load_dotenv

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
load_dotenv('face-attendance/.env')

def create_employees_collection():
    """Create employees collection with average embeddings."""
    
    mongo_uri = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
    mongo_db = os.getenv('MONGO_DB', 'face_attendance')
    
    print(f"Connecting to MongoDB at {mongo_uri}...")
    client = MongoClient(mongo_uri)
    db = client[mongo_db]
    
    # Get embeddings from individual collections
    michael_embeddings = list(db['michael_embeddings'].find())
    witness_embeddings = list(db['witness_embeddings'].find())
    
    print(f"\nFound {len(michael_embeddings)} michael embeddings")
    print(f"Found {len(witness_embeddings)} witness embeddings")
    
    if not michael_embeddings or not witness_embeddings:
        print("\nError: No embeddings found. Please run save_embeddings_to_mongo.py first.")
        client.close()
        return
    
    # Calculate average embeddings
    print("\nCalculating average embeddings...")
    michael_avg = np.mean([e['embedding'] for e in michael_embeddings], axis=0).tolist()
    witness_avg = np.mean([e['embedding'] for e in witness_embeddings], axis=0).tolist()
    
    timestamp = datetime.utcnow().isoformat()
    
    # Create employee documents
    employees = [
        {
            "employee_id": "EMP001",
            "name": "Michael",
            "role": "Software Engineer",
            "department": "AI & Machine Vision",
            "employment_status": "active",
            "leave_status": "none",
            "shift_start": "09:00",
            "shift_end": "17:00",
            "email": "michael@company.com",
            "phone": "+263718822582",
            "embedding": michael_avg,
            "total_training_samples": len(michael_embeddings),
            "label": 0,
            "created_at": timestamp,
            "updated_at": timestamp
        },
        {
            "employee_id": "EMP002",
            "name": "Witness",
            "role": "Data Analyst",
            "department": "AI & Machine Vision",
            "employment_status": "active",
            "leave_status": "none",
            "shift_start": "09:00",
            "shift_end": "17:00",
            "email": "witness@company.com",
            "phone": "+263785800241",
            "embedding": witness_avg,
            "total_training_samples": len(witness_embeddings),
            "label": 1,
            "created_at": timestamp,
            "updated_at": timestamp
        }
    ]
    
    # Create/clear employees collection
    employees_collection = db['employees']
    print("\nClearing existing employees collection...")
    employees_collection.delete_many({})
    
    # Insert employees
    print("Inserting employee records...")
    result = employees_collection.insert_many(employees)
    print(f"✓ Inserted {len(result.inserted_ids)} employees")
    
    # Create indexes for fast lookup
    print("\nCreating indexes...")
    employees_collection.create_index("employee_id", unique=True)
    employees_collection.create_index("name")
    employees_collection.create_index("employment_status")
    print("✓ Indexes created")
    
    # Verify
    print("\n--- Verification ---")
    for emp in employees_collection.find():
        print(f"\nEmployee ID: {emp['employee_id']}")
        print(f"  Name: {emp['name']}")
        print(f"  Role: {emp['role']}")
        print(f"  Department: {emp['department']}")
        print(f"  Status: {emp['employment_status']}")
        print(f"  Shift: {emp['shift_start']} - {emp['shift_end']}")
        print(f"  Email: {emp['email']}")
        print(f"  Training samples: {emp['total_training_samples']}")
        print(f"  Embedding length: {len(emp['embedding'])}")
        print(f"  First 5 values: {emp['embedding'][:5]}")
    
    print("\n✓ Successfully created employees collection!")
    print(f"  Database: {mongo_db}")
    print(f"  Collection: employees")
    print(f"  Total employees: {employees_collection.count_documents({})}")
    
    client.close()


if __name__ == '__main__':
    create_employees_collection()
