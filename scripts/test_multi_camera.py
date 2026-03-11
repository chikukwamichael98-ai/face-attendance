import requests
import json

BASE_URL = "http://localhost:8000/live"

print("=" * 60)
print("TESTING MULTI-CAMERA ENDPOINTS")
print("=" * 60)

# 1. Check status
print("\n1. Checking system status...")
response = requests.get(f"{BASE_URL}/status")
print(f"Status: {response.status_code}")
print(json.dumps(response.json(), indent=2))

# 2. Add laptop camera
print("\n2. Adding laptop camera (index 0)...")
response = requests.post(f"{BASE_URL}/add?camera_id=laptop&camera_source=0")
print(f"Status: {response.status_code}")
print(json.dumps(response.json(), indent=2))

# 3. Add USB webcam
print("\n3. Adding USB webcam (index 1)...")
response = requests.post(f"{BASE_URL}/add?camera_id=usb_cam&camera_source=1")
print(f"Status: {response.status_code}")
if response.status_code == 200:
    print(json.dumps(response.json(), indent=2))
else:
    print(f"Note: {response.text} (normal if you don't have USB webcam)")

# 4. Add CCTV example (will fail without real CCTV)
print("\n4. Adding CCTV camera example...")
response = requests.post(
    f"{BASE_URL}/add",
    params={
        "camera_id": "entrance_cctv",
        "camera_source": "rtsp://admin:admin@192.168.1.100:554/stream"
    }
)
print(f"Status: {response.status_code}")
print(json.dumps(response.json(), indent=2))

# 5. List all cameras
print("\n5. Listing all cameras...")
response = requests.get(f"{BASE_URL}/list")
print(f"Status: {response.status_code}")
print(json.dumps(response.json(), indent=2))

# 6. Recognize from laptop camera
print("\n6. Testing face recognition from laptop camera...")
response = requests.get(f"{BASE_URL}/recognize/laptop")
print(f"Status: {response.status_code}")
print(json.dumps(response.json(), indent=2))

# 7. Remove CCTV camera
print("\n7. Removing CCTV camera...")
response = requests.delete(f"{BASE_URL}/remove/entrance_cctv")
print(f"Status: {response.status_code}")
print(json.dumps(response.json(), indent=2))

# 8. Final camera list
print("\n8. Final camera list...")
response = requests.get(f"{BASE_URL}/list")
print(f"Status: {response.status_code}")
print(json.dumps(response.json(), indent=2))

print("\n" + "=" * 60)
print("MULTI-CAMERA TEST COMPLETE")
print("=" * 60)
