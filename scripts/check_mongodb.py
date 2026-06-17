from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017")
db = client["face_attendance"]

print("Database:", db.name)
print("Collections:", db.list_collection_names())

print("\nEmployees:")
count = 0

for emp in db.employees.find({}, {"_id": 1, "employee_id": 1, "name": 1}):
    print(emp)
    count += 1

print(f"\nTotal employees: {count}")