import requests
import json

BASE_URL = "http://localhost:8000/live"

print("=" * 60)
print("TESTING LIVE RECOGNITION")
print("=" * 60)

# 1. Check system status
print("\n1. Checking system status...")
response = requests.get(f"{BASE_URL}/status")
print(f"Status: {response.status_code}")
result = response.json()
print(json.dumps(result, indent=2))

# 2. List current cameras
print("\n2. Listing current cameras...")
response = requests.get(f"{BASE_URL}/list")
result = response.json()
print(json.dumps(result, indent=2))

# 3. Add laptop camera if not exists
cameras = result.get("cameras", {})
if "laptop" not in cameras:
    print("\n3. Adding laptop camera...")
    response = requests.post(f"{BASE_URL}/add?camera_id=laptop&camera_source=0")
    print(f"Status: {response.status_code}")
    print(json.dumps(response.json(), indent=2))
else:
    print("\n3. Laptop camera already exists")

# 4. Test face recognition from laptop camera
print("\n4. Running face recognition on laptop camera...")
print("Please look at your camera now!")
response = requests.get(f"{BASE_URL}/recognize/laptop")
print(f"Status: {response.status_code}")
result = response.json()
print(json.dumps(result, indent=2))

if result.get("recognized"):
    print(f"\n✅ SUCCESS! Recognized {len(result['recognized'])} person(s):")
    for person in result['recognized']:
        print(f"   - {person['name']} ({person['employee_id']})")
        print(f"     Status: {person['status']}")
        print(f"     Distance: {person['distance']:.4f}")
        print(f"     Camera: {person['camera']}")
else:
    print(f"\n⚠️  No faces recognized")
    print(f"   Total faces detected: {result.get('total_faces', 0)}")
    if result.get('total_faces', 0) > 0:
        print("   Faces were detected but not recognized (distance > threshold)")

print("\n" + "=" * 60)
print("TEST COMPLETE")
print("=" * 60)
