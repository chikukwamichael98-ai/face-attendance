"""Test FastAPI endpoints for face-attendance system."""
import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:8000"

def print_section(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")

def test_employees_list():
    print_section("TEST: GET /employees/ - List all employees")
    response = requests.get(f"{BASE_URL}/employees/")
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"Total employees: {len(data)}")
        for emp in data:
            print(f"  - {emp.get('name')} ({emp.get('employee_id')})")
            print(f"    Role: {emp.get('role')}")
            print(f"    Department: {emp.get('department')}")
            print(f"    Phone: {emp.get('phone')}")
    else:
        print(f"Error: {response.text}")
    return response

def test_employee_detail(employee_id):
    print_section(f"TEST: GET /employees/{employee_id} - Get employee details")
    response = requests.get(f"{BASE_URL}/employees/{employee_id}")
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        emp = response.json()
        print(f"Employee: {emp.get('name')}")
        print(f"  ID: {emp.get('employee_id')}")
        print(f"  Role: {emp.get('role')}")
        print(f"  Department: {emp.get('department')}")
        print(f"  Status: {emp.get('employment_status')}")
        print(f"  Phone: {emp.get('phone')}")
        print(f"  Email: {emp.get('email')}")
        print(f"  Shift: {emp.get('shift_start')} - {emp.get('shift_end')}")
        print(f"  Has embedding: {'embedding' in emp}")
    else:
        print(f"Error: {response.text}")
    return response

def test_attendance_log():
    print_section("TEST: POST /attendance/log - Manual attendance logging")
    payload = {
        "employee_id": "EMP001",
        "employee_name": "Michael",
        "notes": "API test entry"
    }
    response = requests.post(f"{BASE_URL}/attendance/log", json=payload)
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"Success: {data.get('message')}")
        print(f"Timestamp: {data.get('timestamp')}")
    else:
        print(f"Error: {response.text}")
    return response

def test_attendance_recent():
    print_section("TEST: GET /attendance/recent - Recent attendance records")
    response = requests.get(f"{BASE_URL}/attendance/recent?limit=10")
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        records = response.json()
        print(f"Total records: {len(records)}")
        for i, rec in enumerate(records[:5], 1):
            print(f"\n  {i}. Employee: {rec.get('employee_name')} ({rec.get('employee_id')})")
            print(f"     Time: {rec.get('timestamp')}")
            print(f"     Confidence: {rec.get('confidence', 'N/A')}")
            if 'distance' in rec:
                print(f"     Distance: {rec.get('distance')}")
    else:
        print(f"Error: {response.text}")
    return response

def test_embeddings_list():
    print_section("TEST: GET /embeddings/list - List embeddings")
    response = requests.get(f"{BASE_URL}/embeddings/list")
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"Total embeddings: {len(data)}")
        for emp_id, emb_list in data.items():
            print(f"  {emp_id}: {len(emb_list)} embeddings")
    else:
        print(f"Error: {response.text}")
    return response

def test_health_check():
    print_section("TEST: Health Check / Root Endpoint")
    try:
        response = requests.get(BASE_URL)
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            print(f"Response: {response.json() if response.headers.get('content-type') == 'application/json' else response.text}")
        else:
            print(f"Response: {response.text}")
    except Exception as e:
        print(f"Error: {e}")

def main():
    print("\n" + "="*60)
    print("  Face Attendance API - Endpoint Testing")
    print("  Base URL: " + BASE_URL)
    print("="*60)
    
    results = []
    
    try:
        # Test 1: Health check
        test_health_check()
        
        # Test 2: List employees
        r = test_employees_list()
        results.append(("GET /employees/", r.status_code == 200))
        
        # Test 3: Get employee detail
        r = test_employee_detail("EMP001")
        results.append(("GET /employees/EMP001", r.status_code == 200))
        
        r = test_employee_detail("EMP002")
        results.append(("GET /employees/EMP002", r.status_code == 200))
        
        # Test 4: Log attendance
        r = test_attendance_log()
        results.append(("POST /attendance/log", r.status_code == 200))
        
        # Test 5: Get recent attendance
        r = test_attendance_recent()
        results.append(("GET /attendance/recent", r.status_code == 200))
        
        # Test 6: List embeddings
        r = test_embeddings_list()
        results.append(("GET /embeddings/list", r.status_code == 200))
        
    except requests.exceptions.ConnectionError:
        print("\n❌ ERROR: Cannot connect to API server at", BASE_URL)
        print("Make sure the FastAPI server is running:")
        print("  uvicorn app.main:app --host 0.0.0.0 --port 8000")
        return
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        return
    
    # Summary
    print_section("TEST SUMMARY")
    passed = sum(1 for _, success in results if success)
    total = len(results)
    
    for endpoint, success in results:
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"  {status} - {endpoint}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("✅ All tests passed!")
    else:
        print(f"⚠️  {total - passed} test(s) failed")

if __name__ == "__main__":
    main()
