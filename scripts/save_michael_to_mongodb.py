"""Save Michael's mean face embedding to MongoDB.

This script reads runs/facenet/embeddings.json, extracts Michael embeddings,
computes their mean, normalizes it, upserts a single employee record in
MongoDB, and prints the saved document summary.
"""

import json
import os
import sys
from typing import Any, Dict

import numpy as np
from pymongo import MongoClient


def load_embeddings(embeddings_path: str) -> Dict[str, Any]:
    with open(embeddings_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def l2_normalize(vector: np.ndarray) -> np.ndarray:
    norm = np.linalg.norm(vector)
    return vector / norm if norm > 0 else vector


def save_michael_to_mongodb() -> None:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    embeddings_path = os.path.normpath(
        os.path.join(script_dir, '..', 'runs', 'facenet', 'embeddings.json')
    )

    print(f"Loading embeddings from {embeddings_path}...")
    if not os.path.exists(embeddings_path):
        print(f"Error: embeddings file not found: {embeddings_path}")
        sys.exit(1)

    data = load_embeddings(embeddings_path)
    embeddings = data.get('embeddings', [])

    michael_embeddings = [item for item in embeddings if item.get('person') == 'michael']
    count = len(michael_embeddings)
    print(f"Number of Michael embeddings found: {count}")

    if count == 0:
        print("Error: No Michael embeddings found in the file.")
        sys.exit(1)

    embedding_array = np.array([item['embedding'] for item in michael_embeddings], dtype=np.float64)
    mean_embedding = np.mean(embedding_array, axis=0)
    normalized_embedding = l2_normalize(mean_embedding)
    embedding_list = normalized_embedding.tolist()

    print(f"Embedding length: {len(embedding_list)}")

    mongo_uri = os.getenv('MONGO_URI', 'mongodb://localhost:27017')
    mongo_db = os.getenv('MONGO_DB', 'face_attendance')
    collection_name = 'employees'

    try:
        print(f"Connecting to MongoDB at {mongo_uri}...")
        client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
        client.admin.command('ping')
        db = client[mongo_db]
        collection = db[collection_name]

        employee_doc = {
            '_id': 'michael',
            'employee_id': 'EMP001',
            'name': 'Michael',
            'role': 'Software Engineer',
            'department': 'AI & Machine Vision',
            'employment_status': 'active',
            'leave_status': 'none',
            'embedding': embedding_list,
            'model_version': 'facenet_v1',
        }

        result = collection.update_one(
            {'_id': 'michael'},
            {'$set': employee_doc},
            upsert=True,
        )

        success = result.acknowledged and (result.matched_count > 0 or result.upserted_id is not None)
        print(f"Update succeeded: {success}")
        print(f"Matched count: {result.matched_count}, Modified count: {result.modified_count}, Upserted id: {result.upserted_id}")

        saved_doc = collection.find_one({'_id': 'michael'})
        if not saved_doc:
            print("Error: Failed to query saved Michael document after write.")
            sys.exit(1)

        summary = {
            '_id': saved_doc.get('_id'),
            'employee_id': saved_doc.get('employee_id'),
            'name': saved_doc.get('name'),
            'role': saved_doc.get('role'),
            'department': saved_doc.get('department'),
            'employment_status': saved_doc.get('employment_status'),
            'leave_status': saved_doc.get('leave_status'),
            'model_version': saved_doc.get('model_version'),
            'embedding_length': len(saved_doc.get('embedding', [])),
        }

        print("Saved document summary:")
        for key, value in summary.items():
            print(f"  {key}: {value}")

    except Exception as e:
        print(f"Failure: could not save Michael embedding to MongoDB: {e}")
        sys.exit(1)
    finally:
        try:
            client.close()
        except Exception:
            pass


if __name__ == '__main__':
    save_michael_to_mongodb()
