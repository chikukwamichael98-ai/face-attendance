from pymongo import MongoClient
from datetime import datetime

client = MongoClient('mongodb://localhost:27017')
db = client['face_attendance']
attendance_col = db['attendance']

print("=" * 60)
print("RECENT ATTENDANCE LOGS")
print("=" * 60)

# Get recent attendance records
records = list(attendance_col.find().sort("timestamp", -1).limit(10))

if records:
    for i, record in enumerate(records, 1):
        timestamp = record.get('timestamp', 'N/A')
        if isinstance(timestamp, datetime):
            timestamp = timestamp.strftime('%Y-%m-%d %H:%M:%S')
        
        print(f"\n{i}. {record.get('name', 'Unknown')}")
        print(f"   Employee ID: {record.get('employee_id', 'N/A')}")
        print(f"   Department: {record.get('department', 'N/A')}")
        print(f"   Status: {record.get('status', 'N/A').upper()}")
        print(f"   Camera: {record.get('camera_id', 'N/A')}")
        print(f"   Time: {timestamp}")
        if 'confidence_distance' in record:
            print(f"   Distance: {record['confidence_distance']:.4f}")
else:
    print("\nNo attendance records found.")

print("\n" + "=" * 60)
print(f"TOTAL RECORDS: {attendance_col.count_documents({})}")
print("=" * 60)

client.close()
