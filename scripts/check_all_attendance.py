from pymongo import MongoClient
from datetime import datetime

client = MongoClient('mongodb://localhost:27017')
db = client['face_attendance']
attendance_col = db['attendance']

print("=" * 60)
print("ALL ATTENDANCE RECORDS")
print("=" * 60)

# Get all attendance records
records = list(attendance_col.find().sort("timestamp", -1))

if records:
    michael_count = 0
    witness_count = 0
    
    for i, record in enumerate(records, 1):
        timestamp = record.get('timestamp', 'N/A')
        if isinstance(timestamp, datetime):
            timestamp = timestamp.strftime('%Y-%m-%d %H:%M:%S')
        
        name = record.get('name', 'Unknown')
        emp_id = record.get('employee_id', 'N/A')
        
        if 'Michael' in name or emp_id == 'EMP001':
            michael_count += 1
        if 'Witness' in name or emp_id == 'EMP002':
            witness_count += 1
        
        print(f"\n{i}. {name}")
        print(f"   Employee ID: {emp_id}")
        print(f"   Department: {record.get('department', 'N/A')}")
        print(f"   Status: {record.get('status', 'N/A').upper()}")
        print(f"   Camera: {record.get('camera_id', 'N/A')}")
        print(f"   Time: {timestamp}")
    
    print("\n" + "=" * 60)
    print(f"SUMMARY:")
    print(f"  Michael (EMP001): {michael_count} records")
    print(f"  Witness (EMP002): {witness_count} records")
    print(f"  Total: {len(records)} records")
    print("=" * 60)
else:
    print("\nNo attendance records found.")
    print("=" * 60)

client.close()
