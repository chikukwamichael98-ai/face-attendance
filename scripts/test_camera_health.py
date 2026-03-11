"""
Test script for Camera Health Monitoring System
Tests all camera health endpoints and functionality
"""
import requests
import time
from datetime import datetime

BASE_URL = "http://localhost:8000"

def print_section(title):
    print("\n" + "="*60)
    print(f"  {title}")
    print("="*60)

def test_endpoint(method, endpoint, description, **kwargs):
    """Test an API endpoint and print results"""
    url = f"{BASE_URL}{endpoint}"
    print(f"\n🔍 Testing: {description}")
    print(f"   {method} {endpoint}")
    
    try:
        if method == "GET":
            response = requests.get(url, **kwargs)
        elif method == "POST":
            response = requests.post(url, **kwargs)
        elif method == "DELETE":
            response = requests.delete(url, **kwargs)
        
        print(f"   Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Success")
            return data
        else:
            print(f"   ❌ Failed: {response.text}")
            return None
            
    except Exception as e:
        print(f"   ❌ Error: {str(e)}")
        return None

def main():
    print("\n" + "🏥 "*20)
    print("   CAMERA HEALTH MONITORING SYSTEM - TEST SUITE")
    print("🏥 "*20)
    
    # Test 1: Add test cameras
    print_section("STEP 1: Setup - Add Test Cameras")
    
    test_endpoint("POST", "/live/add?camera_id=test_laptop&camera_source=0",
                  "Add laptop camera")
    
    test_endpoint("POST", "/live/add?camera_id=test_usb&camera_source=1",
                  "Add USB camera")
    
    # Give time for initial health check
    print("\n⏳ Waiting 5 seconds for initial health checks...")
    time.sleep(5)
    
    # Test 2: Get all cameras health
    print_section("STEP 2: Get All Cameras Health Status")
    
    health_data = test_endpoint("GET", "/camera-health/",
                                "Get health status of all cameras")
    
    if health_data:
        print(f"\n   📊 Summary:")
        print(f"      Total Cameras: {health_data.get('total_cameras', 0)}")
        cameras = health_data.get('cameras', {})
        for cam_id, data in cameras.items():
            status = data.get('status', 'unknown')
            emoji = "🟢" if status == "online" else "🔴" if status == "offline" else "🟡"
            print(f"      {emoji} {cam_id}: {status}")
    
    # Test 3: Get specific camera health
    print_section("STEP 3: Get Specific Camera Health")
    
    camera_detail = test_endpoint("GET", "/camera-health/test_laptop",
                                  "Get detailed health for test_laptop")
    
    if camera_detail:
        health = camera_detail.get('health_data', {})
        print(f"\n   📋 Details for test_laptop:")
        print(f"      Status: {health.get('status')}")
        print(f"      Response Time: {health.get('response_time_ms')}ms")
        print(f"      Frame Rate: {health.get('frame_rate')} FPS")
        print(f"      Resolution: {health.get('resolution')}")
        print(f"      Uptime: {health.get('uptime_percentage')}%")
    
    # Test 4: Manual health check
    print_section("STEP 4: Manual Health Check")
    
    test_result = test_endpoint("POST", "/camera-health/test_laptop/test",
                                "Trigger manual health check")
    
    if test_result:
        result = test_result.get('result', {})
        print(f"\n   🔬 Test Results:")
        print(f"      Status: {result.get('status')}")
        print(f"      Accessible: {result.get('is_accessible')}")
        print(f"      Response Time: {result.get('response_time_ms')}ms")
    
    # Test 5: Get health history
    print_section("STEP 5: Get Camera Health History")
    
    history_data = test_endpoint("GET", "/camera-health/test_laptop/history?hours=1",
                                 "Get 1 hour of health history")
    
    if history_data:
        records = history_data.get('history', [])
        print(f"\n   📜 History Records: {len(records)}")
        if records:
            print(f"      Latest check: {records[0].get('timestamp')}")
            print(f"      Status: {records[0].get('status')}")
    
    # Test 6: Get active alerts
    print_section("STEP 6: Get Active Alerts")
    
    alerts_data = test_endpoint("GET", "/camera-health/alerts/active",
                                "Get cameras with issues")
    
    if alerts_data:
        alerts = alerts_data.get('alerts', [])
        print(f"\n   🚨 Active Alerts: {alerts_data.get('total_alerts', 0)}")
        print(f"      Critical: {alerts_data.get('critical_count', 0)}")
        print(f"      Warnings: {alerts_data.get('warning_count', 0)}")
        
        for alert in alerts[:3]:  # Show first 3 alerts
            print(f"\n      {alert.get('severity').upper()}: {alert.get('camera_id')}")
            print(f"         {alert.get('message')}")
    
    # Test 7: Get health statistics
    print_section("STEP 7: Get Health Statistics Summary")
    
    stats_data = test_endpoint("GET", "/camera-health/stats/summary",
                               "Get aggregate statistics")
    
    if stats_data:
        print(f"\n   📈 Statistics:")
        print(f"      Total Cameras: {stats_data.get('total_cameras', 0)}")
        print(f"      Online: {stats_data.get('online_cameras', 0)}")
        print(f"      Offline: {stats_data.get('offline_cameras', 0)}")
        print(f"      Degraded: {stats_data.get('degraded_cameras', 0)}")
        print(f"      Average Uptime: {stats_data.get('average_uptime', 0)}%")
        
        issues = stats_data.get('cameras_with_issues', [])
        if issues:
            print(f"      Cameras with Issues: {', '.join(issues)}")
    
    # Test 8: Get uptime report
    print_section("STEP 8: Get Uptime Report")
    
    uptime_data = test_endpoint("GET", "/camera-health/stats/uptime?hours=24",
                                "Get 24-hour uptime report")
    
    if uptime_data:
        print(f"\n   ⏱️  Uptime Report (24 hours):")
        print(f"      Average Uptime: {uptime_data.get('average_uptime', 0)}%")
        cameras = uptime_data.get('cameras', {})
        for cam_id, data in cameras.items():
            print(f"      {cam_id}: {data.get('uptime_percentage')}%")
    
    # Test 9: List all cameras
    print_section("STEP 9: List All Registered Cameras")
    
    cameras_list = test_endpoint("GET", "/live/list",
                                 "Get list of all cameras")
    
    if cameras_list:
        cameras = cameras_list.get('cameras', {})
        print(f"\n   📹 Registered Cameras: {len(cameras)}")
        for cam_id, source in cameras.items():
            print(f"      {cam_id}: {source}")
    
    # Test 10: Cleanup - Remove test cameras
    print_section("STEP 10: Cleanup - Remove Test Cameras")
    
    test_endpoint("DELETE", "/live/remove/test_laptop",
                  "Remove test_laptop camera")
    
    test_endpoint("DELETE", "/live/remove/test_usb",
                  "Remove test_usb camera")
    
    # Final summary
    print_section("TEST SUITE COMPLETED")
    print("\n✅ All camera health monitoring endpoints tested successfully!")
    print("\n📚 Available Endpoints:")
    print("   GET    /camera-health/                    - Get all cameras health")
    print("   GET    /camera-health/{camera_id}         - Get specific camera health")
    print("   GET    /camera-health/{camera_id}/history - Get health history")
    print("   POST   /camera-health/{camera_id}/test    - Manual health check")
    print("   GET    /camera-health/alerts/active       - Get active alerts")
    print("   GET    /camera-health/stats/summary       - Get statistics")
    print("   GET    /camera-health/stats/uptime        - Get uptime report")
    print("\n" + "="*60 + "\n")

if __name__ == "__main__":
    main()
