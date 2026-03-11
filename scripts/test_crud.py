"""Test CRUD endpoints for employees."""
import requests
import json

BASE_URL = "http://localhost:8000"

def print_section(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")

def test_create_employee():
    print_section("TEST: POST /employees/ - Create new employee")
    
    new_employee = {
        "employee_id": "EMP003",
        "name": "John Doe",
        "role": "Frontend Developer",
        "department": "Engineering",
        "employment_status": "active",
        "leave_status": "none",
        "shift_start": "08:30",
        "shift_end": "16:30",
        "email": "john.doe@company.com",
        "phone": "+1234567892"
    }
    
    response = requests.post(f"{BASE_URL}/employees/", json=new_employee)
    print(f"Status: {response.status_code}")
    
    if response.status_code == 201:
        data = response.json()
        print(f"✓ {data['message']}")
        print(f"Employee ID: {data['employee_id']}")
        print(f"Name: {data['data']['name']}")
        print(f"Role: {data['data']['role']}")
    else:
        print(f"Error: {response.text}")
    
    return response

def test_update_employee(emp_id):
    print_section(f"TEST: PUT /employees/{emp_id} - Update employee")
    
    updates = {
        "role": "Senior Frontend Developer",
        "phone": "+1234567899"
    }
    
    response = requests.put(f"{BASE_URL}/employees/{emp_id}", json=updates)
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✓ {data['message']}")
        print(f"Updated role: {data['data']['role']}")
        print(f"Updated phone: {data['data']['phone']}")
    else:
        print(f"Error: {response.text}")
    
    return response

def test_get_employee(emp_id):
    print_section(f"TEST: GET /employees/{emp_id} - Get employee details")
    
    response = requests.get(f"{BASE_URL}/employees/{emp_id}")
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        emp = response.json()
        print(f"Name: {emp['name']}")
        print(f"Role: {emp['role']}")
        print(f"Phone: {emp['phone']}")
        print(f"Email: {emp['email']}")
    else:
        print(f"Error: {response.text}")
    
    return response

def test_delete_employee(emp_id):
    print_section(f"TEST: DELETE /employees/{emp_id} - Delete employee")
    
    response = requests.delete(f"{BASE_URL}/employees/{emp_id}")
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✓ {data['message']}")
        print(f"Deleted count: {data['deleted_count']}")
    else:
        print(f"Error: {response.text}")
    
    return response

def test_list_employees():
    print_section("TEST: GET /employees/ - List all employees")
    
    response = requests.get(f"{BASE_URL}/employees/")
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        employees = response.json()
        print(f"Total employees: {len(employees)}")
        for emp in employees:
            print(f"  - {emp['name']} ({emp['employee_id']}) - {emp['role']}")
    else:
        print(f"Error: {response.text}")
    
    return response

def main():
    print("\n" + "="*60)
    print("  Employee CRUD Endpoints Test")
    print("  Base URL: " + BASE_URL)
    print("="*60)
    
    results = []
    
    try:
        # Test 1: List initial employees
        r = test_list_employees()
        results.append(("GET /employees/ (initial)", r.status_code == 200))
        
        # Test 2: Create new employee
        r = test_create_employee()
        results.append(("POST /employees/", r.status_code == 201))
        
        # Test 3: Get the new employee
        r = test_get_employee("EMP003")
        results.append(("GET /employees/EMP003", r.status_code == 200))
        
        # Test 4: Update the employee
        r = test_update_employee("EMP003")
        results.append(("PUT /employees/EMP003", r.status_code == 200))
        
        # Test 5: Verify update by getting again
        r = test_get_employee("EMP003")
        results.append(("GET /employees/EMP003 (after update)", r.status_code == 200))
        
        # Test 6: List all employees (should include new one)
        r = test_list_employees()
        results.append(("GET /employees/ (with new)", r.status_code == 200))
        
        # Test 7: Delete the employee
        r = test_delete_employee("EMP003")
        results.append(("DELETE /employees/EMP003", r.status_code == 200))
        
        # Test 8: Verify deletion
        r = test_get_employee("EMP003")
        results.append(("GET /employees/EMP003 (after delete)", r.status_code == 404))
        
    except requests.exceptions.ConnectionError:
        print("\n❌ ERROR: Cannot connect to API server at", BASE_URL)
        print("Make sure the FastAPI server is running")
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
        print("✅ All CRUD tests passed!")
    else:
        print(f"⚠️  {total - passed} test(s) failed")

if __name__ == "__main__":
    main()
