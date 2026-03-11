"""Check and display employees collection in MongoDB."""
import os
import sys
from pymongo import MongoClient
from dotenv import load_dotenv

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
load_dotenv('face-attendance/.env')

mongo_uri = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
mongo_db = os.getenv('MONGO_DB', 'face_attendance')

print(f"Connecting to MongoDB at {mongo_uri}...")
client = MongoClient(mongo_uri)
db = client[mongo_db]

# Check all collections
print(f"\nDatabase: {mongo_db}")
print(f"Collections: {db.list_collection_names()}")

# Check employees collection
employees_collection = db['employees']
count = employees_collection.count_documents({})
print(f"\n--- Employees Collection ---")
print(f"Total employees: {count}")

if count > 0:
    print("\nEmployee records:")
    for emp in employees_collection.find():
        print(f"\n  ID: {emp.get('_id')}")
        print(f"  Employee ID: {emp.get('employee_id')}")
        print(f"  Name: {emp.get('name')}")
        print(f"  Role: {emp.get('role')}")
        print(f"  Department: {emp.get('department')}")
        print(f"  Status: {emp.get('employment_status')}")
        print(f"  Leave: {emp.get('leave_status')}")
        print(f"  Has embedding: {'embedding' in emp}")
        if 'embedding' in emp:
            print(f"  Embedding length: {len(emp['embedding'])}")
else:
    print("\nNo employees found in collection.")

client.close()
