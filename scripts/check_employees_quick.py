from pymongo import MongoClient

client = MongoClient('mongodb://localhost:27017')
db = client['face_attendance']
employees = db['employees']

print("=" * 60)
print("EMPLOYEES DATABASE")
print("=" * 60)

for emp in employees.find({}):
    print(f"\nEmployee ID: {emp.get('employee_id', 'N/A')}")
    print(f"Name: {emp.get('name', 'N/A')}")
    print(f"Department: {emp.get('department', 'N/A')}")
    print(f"Phone: {emp.get('phone', 'N/A')}")
    print(f"Label: {emp.get('label', 'N/A')}")
    print(f"Training Samples: {emp.get('total_training_samples', 0)}")
    print(f"Has Embedding: {'✅ Yes' if 'embedding' in emp else '❌ No'}")
    if 'embedding' in emp:
        print(f"Embedding Length: {len(emp['embedding'])}")

print("\n" + "=" * 60)
print(f"TOTAL EMPLOYEES: {employees.count_documents({})}")
print("=" * 60)

client.close()
