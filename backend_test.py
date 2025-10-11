#!/usr/bin/env python3
"""
Comprehensive Backend Testing for FocusLog Application
Tests all API endpoints according to the Arabic review request
"""

import requests
import json
import uuid
from datetime import datetime
import time

# Configuration
BASE_URL = "https://ahlan-hi.preview.emergentagent.com/api"
HEADERS = {"Content-Type": "application/json"}

class FocusLogTester:
    def __init__(self):
        self.base_url = BASE_URL
        self.headers = HEADERS.copy()
        self.auth_token = None
        self.user_id = None
        self.created_tasks = []
        self.focus_sessions = []
        
    def log_test(self, test_name, success, details=""):
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}")
        if details:
            print(f"   Details: {details}")
        if not success:
            print(f"   ❗ This is a critical failure")
        print()
        
    def make_request(self, method, endpoint, data=None, auth_required=False):
        url = f"{self.base_url}{endpoint}"
        headers = self.headers.copy()
        
        if auth_required and self.auth_token:
            headers["Authorization"] = f"Bearer {self.auth_token}"
        
        try:
            if method == "GET":
                response = requests.get(url, headers=headers, timeout=30)
            elif method == "POST":
                response = requests.post(url, headers=headers, json=data, timeout=30)
            elif method == "PATCH":
                response = requests.patch(url, headers=headers, json=data, timeout=30)
            elif method == "DELETE":
                response = requests.delete(url, headers=headers, timeout=30)
            else:
                raise ValueError(f"Unsupported method: {method}")
                
            return response
        except requests.exceptions.RequestException as e:
            print(f"❌ Network error for {method} {endpoint}: {str(e)}")
            return None
    
    def test_user_registration(self):
        """Test user registration with unique username"""
        unique_id = str(uuid.uuid4())[:8]
        user_data = {
            "username": f"محمد_الاختبار_{unique_id}",
            "email": f"test_{unique_id}@focuslog.com", 
            "password": "كلمة_مرور_قوية_123"
        }
        
        response = self.make_request("POST", "/auth/register", user_data)
        
        if response and response.status_code == 200:
            data = response.json()
            if "access_token" in data and "user" in data:
                self.auth_token = data["access_token"]
                self.user_id = data["user"]["id"]
                self.log_test("User Registration", True, f"User created: {data['user']['username']}")
                return True
            else:
                self.log_test("User Registration", False, "Missing token or user data in response")
                return False
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_test("User Registration", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return False
    
    def test_user_login(self):
        """Test user login - using same credentials from registration"""
        if not hasattr(self, 'registration_username'):
            self.log_test("User Login", False, "No registration data available for login test")
            return False
            
        login_data = {
            "username": self.registration_username,
            "password": "كلمة_مرور_قوية_123"
        }
        
        response = self.make_request("POST", "/auth/login", login_data)
        
        if response and response.status_code == 200:
            data = response.json()
            if "access_token" in data:
                self.auth_token = data["access_token"]
                self.log_test("User Login", True, f"Login successful for: {data['user']['username']}")
                return True
            else:
                self.log_test("User Login", False, "Missing access token in response")
                return False
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_test("User Login", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return False
    
    def test_get_current_user(self):
        """Test getting current user info"""
        response = self.make_request("GET", "/auth/me", auth_required=True)
        
        if response and response.status_code == 200:
            data = response.json()
            if "id" in data and "username" in data:
                self.log_test("Get Current User", True, f"User info retrieved: {data['username']}")
                return True
            else:
                self.log_test("Get Current User", False, "Missing user data in response")
                return False
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_test("Get Current User", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return False
    
    def test_create_tasks(self):
        """Test creating multiple tasks with different colors"""
        tasks_data = [
            {"title": "مراجعة التقارير الشهرية", "color_tag": "red"},
            {"title": "إعداد العرض التقديمي", "color_tag": "blue"},
            {"title": "اجتماع الفريق الأسبوعي", "color_tag": "green"},
            {"title": "تطوير الميزة الجديدة", "color_tag": "purple"}
        ]
        
        success_count = 0
        for i, task_data in enumerate(tasks_data):
            response = self.make_request("POST", "/tasks", task_data, auth_required=True)
            
            if response and response.status_code == 200:
                data = response.json()
                if "id" in data and "title" in data:
                    self.created_tasks.append(data)
                    success_count += 1
                    print(f"   ✅ Task {i+1} created: {data['title']} ({data['color_tag']})")
                else:
                    print(f"   ❌ Task {i+1} creation failed: Missing data in response")
            else:
                error_msg = response.json().get("detail", "Unknown error") if response else "No response"
                print(f"   ❌ Task {i+1} creation failed: {error_msg}")
        
        success = success_count == len(tasks_data)
        self.log_test("Create Tasks", success, f"{success_count}/{len(tasks_data)} tasks created successfully")
        return success
    
    def test_get_today_tasks(self):
        """Test getting today's tasks"""
        response = self.make_request("GET", "/tasks/today", auth_required=True)
        
        if response and response.status_code == 200:
            data = response.json()
            if isinstance(data, list):
                self.log_test("Get Today's Tasks", True, f"Retrieved {len(data)} tasks for today")
                return True
            else:
                self.log_test("Get Today's Tasks", False, "Response is not a list")
                return False
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_test("Get Today's Tasks", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return False
    
    def test_update_task(self):
        """Test updating a task"""
        if not self.created_tasks:
            self.log_test("Update Task", False, "No tasks available to update")
            return False
        
        task_id = self.created_tasks[0]["id"]
        update_data = {
            "title": "مراجعة التقارير الشهرية - محدث",
            "color_tag": "yellow"
        }
        
        response = self.make_request("PATCH", f"/tasks/{task_id}", update_data, auth_required=True)
        
        if response and response.status_code == 200:
            data = response.json()
            if data.get("title") == update_data["title"] and data.get("color_tag") == update_data["color_tag"]:
                self.log_test("Update Task", True, f"Task updated successfully: {data['title']}")
                return True
            else:
                self.log_test("Update Task", False, "Task data not updated correctly")
                return False
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_test("Update Task", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return False
    
    def test_start_focus_session(self):
        """Test starting a focus session"""
        if not self.created_tasks:
            self.log_test("Start Focus Session", False, "No tasks available for focus session")
            return False
        
        task_id = self.created_tasks[1]["id"]  # Use second task
        session_data = {
            "task_id": task_id,
            "session_type": "pomodoro"
        }
        
        response = self.make_request("POST", "/focus/start", session_data, auth_required=True)
        
        if response and response.status_code == 200:
            data = response.json()
            if "id" in data and "task_id" in data:
                self.focus_sessions.append(data)
                self.log_test("Start Focus Session", True, f"Focus session started for task: {task_id}")
                return True
            else:
                self.log_test("Start Focus Session", False, "Missing session data in response")
                return False
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_test("Start Focus Session", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return False
    
    def test_stop_focus_session(self):
        """Test stopping a focus session"""
        if not self.focus_sessions:
            self.log_test("Stop Focus Session", False, "No active focus sessions to stop")
            return False
        
        # Wait a moment to ensure some duration
        time.sleep(2)
        
        session_id = self.focus_sessions[0]["id"]
        response = self.make_request("PATCH", f"/focus/{session_id}/stop", auth_required=True)
        
        if response and response.status_code == 200:
            data = response.json()
            if "end_time" in data and "duration_minutes" in data:
                self.log_test("Stop Focus Session", True, f"Focus session stopped. Duration: {data['duration_minutes']} minutes")
                return True
            else:
                self.log_test("Stop Focus Session", False, "Missing end_time or duration in response")
                return False
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_test("Stop Focus Session", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return False
    
    def test_get_task_sessions(self):
        """Test getting focus sessions for a task"""
        if not self.created_tasks:
            self.log_test("Get Task Sessions", False, "No tasks available")
            return False
        
        task_id = self.created_tasks[1]["id"]  # Same task used for focus session
        response = self.make_request("GET", f"/focus/task/{task_id}", auth_required=True)
        
        if response and response.status_code == 200:
            data = response.json()
            if isinstance(data, list):
                self.log_test("Get Task Sessions", True, f"Retrieved {len(data)} focus sessions for task")
                return True
            else:
                self.log_test("Get Task Sessions", False, "Response is not a list")
                return False
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_test("Get Task Sessions", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return False
    
    def test_complete_task(self):
        """Test completing a task"""
        if len(self.created_tasks) < 3:
            self.log_test("Complete Task", False, "Not enough tasks available")
            return False
        
        task_id = self.created_tasks[2]["id"]  # Use third task
        response = self.make_request("PATCH", f"/tasks/{task_id}/complete", auth_required=True)
        
        if response and response.status_code == 200:
            data = response.json()
            if data.get("status") == "completed" and "completed_at" in data:
                self.log_test("Complete Task", True, f"Task completed: {data['title']}")
                return True
            else:
                self.log_test("Complete Task", False, "Task status not updated to completed")
                return False
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_test("Complete Task", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return False
    
    def test_delete_task(self):
        """Test deleting a task"""
        if len(self.created_tasks) < 4:
            self.log_test("Delete Task", False, "Not enough tasks available")
            return False
        
        task_id = self.created_tasks[3]["id"]  # Use fourth task
        response = self.make_request("DELETE", f"/tasks/{task_id}", auth_required=True)
        
        if response and response.status_code == 200:
            data = response.json()
            if "message" in data:
                self.log_test("Delete Task", True, f"Task deleted successfully")
                return True
            else:
                self.log_test("Delete Task", False, "No success message in response")
                return False
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_test("Delete Task", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return False
    
    def test_get_completed_tasks(self):
        """Test getting completed tasks"""
        response = self.make_request("GET", "/tasks/completed", auth_required=True)
        
        if response and response.status_code == 200:
            data = response.json()
            if isinstance(data, list):
                self.log_test("Get Completed Tasks", True, f"Retrieved {len(data)} completed tasks")
                return True
            else:
                self.log_test("Get Completed Tasks", False, "Response is not a list")
                return False
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_test("Get Completed Tasks", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return False
    
    def test_get_analytics(self):
        """Test getting analytics summary"""
        response = self.make_request("GET", "/analytics/summary", auth_required=True)
        
        if response and response.status_code == 200:
            data = response.json()
            required_fields = ["total_completed", "total_focus_hours", "today_completed", "today_focus_minutes"]
            if all(field in data for field in required_fields):
                self.log_test("Get Analytics", True, f"Analytics retrieved: {data['total_completed']} total completed, {data['total_focus_hours']} focus hours")
                return True
            else:
                missing_fields = [field for field in required_fields if field not in data]
                self.log_test("Get Analytics", False, f"Missing fields: {missing_fields}")
                return False
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_test("Get Analytics", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return False
    
    def run_all_tests(self):
        """Run all tests in the specified sequence"""
        print("🚀 Starting FocusLog Backend API Tests")
        print(f"🌐 Testing against: {self.base_url}")
        print("=" * 60)
        
        test_results = []
        
        # Store registration data for login test
        unique_id = str(uuid.uuid4())[:8]
        self.registration_username = f"محمد_الاختبار_{unique_id}"
        
        # Authentication Tests
        print("🔐 AUTHENTICATION TESTS")
        test_results.append(("User Registration", self.test_user_registration()))
        test_results.append(("Get Current User", self.test_get_current_user()))
        
        # Task Management Tests
        print("📋 TASK MANAGEMENT TESTS")
        test_results.append(("Create Tasks", self.test_create_tasks()))
        test_results.append(("Get Today's Tasks", self.test_get_today_tasks()))
        test_results.append(("Update Task", self.test_update_task()))
        test_results.append(("Complete Task", self.test_complete_task()))
        test_results.append(("Delete Task", self.test_delete_task()))
        test_results.append(("Get Completed Tasks", self.test_get_completed_tasks()))
        
        # Focus Session Tests
        print("🎯 FOCUS SESSION TESTS")
        test_results.append(("Start Focus Session", self.test_start_focus_session()))
        test_results.append(("Stop Focus Session", self.test_stop_focus_session()))
        test_results.append(("Get Task Sessions", self.test_get_task_sessions()))
        
        # Analytics Tests
        print("📊 ANALYTICS TESTS")
        test_results.append(("Get Analytics", self.test_get_analytics()))
        
        # Summary
        print("=" * 60)
        print("📋 TEST SUMMARY")
        print("=" * 60)
        
        passed = sum(1 for _, result in test_results if result)
        total = len(test_results)
        
        for test_name, result in test_results:
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"{status} {test_name}")
        
        print(f"\n🎯 OVERALL RESULT: {passed}/{total} tests passed")
        
        if passed == total:
            print("🎉 All tests passed! Backend API is working correctly.")
        else:
            print(f"⚠️  {total - passed} tests failed. Backend needs attention.")
        
        return test_results

def main():
    """Main function to run the tests"""
    tester = FocusLogTester()
    results = tester.run_all_tests()
    
    # Return exit code based on results
    failed_tests = [name for name, result in results if not result]
    if failed_tests:
        print(f"\n❌ Failed tests: {', '.join(failed_tests)}")
        return 1
    else:
        print("\n✅ All backend tests completed successfully!")
        return 0

if __name__ == "__main__":
    exit(main())