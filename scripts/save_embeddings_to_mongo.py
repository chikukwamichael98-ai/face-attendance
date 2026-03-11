"""Save michael and witness embeddings separately to MongoDB.

This script reads embeddings.json and saves michael and witness embeddings
to separate MongoDB collections for easier querying and management.

Usage:
  python scripts/save_embeddings_to_mongo.py --embeddings face-attendance/runs/facenet/embeddings.json
"""
import argparse
import json
import os
import sys
from datetime import datetime

# Add parent directory to path to import from app
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from pymongo import MongoClient
from dotenv import load_dotenv

# Load environment variables
load_dotenv('face-attendance/.env')

def save_embeddings_to_mongo(embeddings_path):
    """Save embeddings to MongoDB, separated by person."""
    
    # Load embeddings
    print(f"Loading embeddings from {embeddings_path}...")
    with open(embeddings_path, 'r') as f:
        data = json.load(f)
    
    class_to_idx = data['class_to_idx']
    embeddings = data['embeddings']
    
    # Separate embeddings by person
    michael_embeddings = [e for e in embeddings if e['person'] == 'michael']
    witness_embeddings = [e for e in embeddings if e['person'] == 'witness']
    
    print(f"\nFound {len(michael_embeddings)} michael embeddings")
    print(f"Found {len(witness_embeddings)} witness embeddings")
    
    # Connect to MongoDB
    mongo_uri = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
    mongo_db = os.getenv('MONGO_DB', 'face_attendance')
    
    print(f"\nConnecting to MongoDB at {mongo_uri}...")
    client = MongoClient(mongo_uri)
    db = client[mongo_db]
    
    # Create collections
    michael_collection = db['michael_embeddings']
    witness_collection = db['witness_embeddings']
    
    # Clear existing data
    print("Clearing existing embeddings...")
    michael_collection.delete_many({})
    witness_collection.delete_many({})
    
    # Prepare documents with employee schema
    timestamp = datetime.utcnow().isoformat()
    
    # Employee metadata
    employee_info = {
        'michael': {
            'employee_id': 'EMP001',
            'name': 'Michael',
            'role': 'Software Engineer',
            'department': 'AI & Machine Vision',
            'employment_status': 'active',
            'leave_status': 'none'
        },
        'witness': {
            'employee_id': 'EMP002',
            'name': 'Witness',
            'role': 'Data Analyst',
            'department': 'AI & Machine Vision',
            'employment_status': 'active',
            'leave_status': 'none'
        }
    }
    
    michael_docs = []
    for idx, emb in enumerate(michael_embeddings):
        doc = employee_info['michael'].copy()
        doc.update({
            'embedding': emb['embedding'],
            'embedding_index': idx,
            'label': emb['label'],
            'created_at': timestamp,
            'updated_at': timestamp,
            'model_version': 'facenet_v1'
        })
        michael_docs.append(doc)
    
    witness_docs = []
    for idx, emb in enumerate(witness_embeddings):
        doc = employee_info['witness'].copy()
        doc.update({
            'embedding': emb['embedding'],
            'embedding_index': idx,
            'label': emb['label'],
            'created_at': timestamp,
            'updated_at': timestamp,
            'model_version': 'facenet_v1'
        })
        witness_docs.append(doc)
    
    # Insert into MongoDB
    if michael_docs:
        print(f"\nInserting {len(michael_docs)} michael embeddings...")
        result = michael_collection.insert_many(michael_docs)
        print(f"✓ Inserted {len(result.inserted_ids)} michael documents")
    
    if witness_docs:
        print(f"\nInserting {len(witness_docs)} witness embeddings...")
        result = witness_collection.insert_many(witness_docs)
        print(f"✓ Inserted {len(result.inserted_ids)} witness documents")
    
    # Create metadata collection
    metadata_collection = db['embeddings_metadata']
    metadata_collection.delete_many({'model_version': 'facenet_v1'})
    metadata_collection.insert_one({
        'model_version': 'facenet_v1',
        'class_to_idx': class_to_idx,
        'total_embeddings': len(embeddings),
        'michael_count': len(michael_embeddings),
        'witness_count': len(witness_embeddings),
        'created_at': timestamp,
        'source_file': embeddings_path
    })
    print(f"\n✓ Saved metadata to embeddings_metadata collection")
    
    # Verify
    print("\n--- Verification ---")
    print(f"Michael embeddings in DB: {michael_collection.count_documents({})}")
    print(f"Witness embeddings in DB: {witness_collection.count_documents({})}")
    
    # Show sample
    print("\n--- Sample Michael Document ---")
    sample = michael_collection.find_one()
    if sample:
        print(f"Employee ID: {sample['employee_id']}")
        print(f"Name: {sample['name']}")
        print(f"Role: {sample['role']}")
        print(f"Department: {sample['department']}")
        print(f"Status: {sample['employment_status']}")
        print(f"Label: {sample['label']}")
        print(f"Embedding length: {len(sample['embedding'])}")
        print(f"First 5 values: {sample['embedding'][:5]}")
    
    print("\n--- Sample Witness Document ---")
    sample = witness_collection.find_one()
    if sample:
        print(f"Employee ID: {sample['employee_id']}")
        print(f"Name: {sample['name']}")
        print(f"Role: {sample['role']}")
        print(f"Department: {sample['department']}")
        print(f"Status: {sample['employment_status']}")
        print(f"Label: {sample['label']}")
        print(f"Embedding length: {len(sample['embedding'])}")
        print(f"First 5 values: {sample['embedding'][:5]}")
    
    print("\n✓ Successfully saved embeddings to MongoDB!")
    print(f"  - Database: {mongo_db}")
    print(f"  - Collections: michael_embeddings, witness_embeddings, embeddings_metadata")
    
    client.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--embeddings', default='face-attendance/runs/facenet/embeddings.json',
                        help='Path to embeddings.json file')
    args = parser.parse_args()
    
    if not os.path.exists(args.embeddings):
        print(f"Error: Embeddings file not found: {args.embeddings}")
        sys.exit(1)
    
    save_embeddings_to_mongo(args.embeddings)
