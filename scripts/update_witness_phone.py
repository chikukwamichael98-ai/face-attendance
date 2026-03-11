"""Update Witness's phone number in MongoDB."""
import os
import sys
from pymongo import MongoClient
from dotenv import load_dotenv
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
load_dotenv('face-attendance/.env')

mongo_uri = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
mongo_db = os.getenv('MONGO_DB', 'face_attendance')

print(f"Connecting to MongoDB at {mongo_uri}...")
client = MongoClient(mongo_uri)
db = client[mongo_db]

employees_collection = db['employees']

# Update Witness's phone number
result = employees_collection.update_one(
    {"employee_id": "EMP002"},
    {
        "$set": {
            "phone": "0785800241",
            "updated_at": datetime.utcnow().isoformat()
        }
    }
)

if result.matched_count > 0:
    print(f"✓ Updated Witness's phone number")
    
    # Show updated record
    witness = employees_collection.find_one({"employee_id": "EMP002"})
    print(f"\nUpdated record:")
    print(f"  Employee ID: {witness['employee_id']}")
    print(f"  Name: {witness['name']}")
    print(f"  Phone: {witness['phone']}")
    print(f"  Updated at: {witness['updated_at']}")
else:
    print("Error: Witness not found in database")

client.close()
