"""Inspect employee documents in MongoDB for embedding verification."""

import os
import sys
from pymongo import MongoClient
from dotenv import load_dotenv

# Load environment variables if available
load_dotenv('face-attendance/.env')


def inspect_employees():
    mongo_uri = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
    mongo_db = os.getenv('MONGO_DB', 'face_attendance')
    collection_name = 'employees'

    print(f"Connecting to MongoDB at {mongo_uri}...")
    client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
    db = client[mongo_db]
    employees = db[collection_name]

    total = 0
    print(f"\nInspecting collection: {mongo_db}.{collection_name}\n")

    for doc in employees.find({}):
        total += 1
        _id = doc.get('_id')
        employee_id = doc.get('employee_id')
        name = doc.get('name')
        embedding = doc.get('embedding')
        has_embedding = embedding is not None
        emb_length = len(embedding) if isinstance(embedding, (list, tuple)) else 0
        emb_preview = embedding[:5] if isinstance(embedding, (list, tuple)) else []

        print(f"_id: {_id}")
        print(f"employee_id: {employee_id}")
        print(f"name: {name}")
        print(f"embedding exists: {has_embedding}")
        print(f"embedding length: {emb_length}")
        print(f"embedding first 5 values: {emb_preview}")
        print("-" * 60)

    print(f"Total employee documents: {total}")
    client.close()


if __name__ == '__main__':
    inspect_employees()
