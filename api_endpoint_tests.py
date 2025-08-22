#!/usr/bin/env python3
"""
Comprehensive API endpoint testing script for Resume AI application.
Tests all endpoints available at http://localhost:8000/docs to ensure they work as expected.
"""

import asyncio
import json
import aiohttp
import time
from typing import Dict, Any, Optional, List
from datetime import datetime
import tempfile
import os

class APITester:
    """Comprehensive API endpoint tester."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.session: Optional[aiohttp.ClientSession] = None
        self.test_results: List[Dict[str, Any]] = []
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    def log_test_result(self, test_name: str, endpoint: str, method: str, 
                       status_code: int, success: bool, details: str = "", 
                       response_data: Any = None, duration_ms: float = 0):
        """Log test result."""
        result = {
            "test_name": test_name,
            "endpoint": endpoint,
            "method": method,
            "status_code": status_code,
            "success": success,
            "details": details,
            "response_data": response_data,
            "duration_ms": round(duration_ms, 2),
            "timestamp": datetime.now().isoformat()
        }
        self.test_results.append(result)
        
        status_symbol = "✅" if success else "❌"
        print(f"{status_symbol} {test_name}: {method} {endpoint} -> {status_code} ({duration_ms:.2f}ms)")
        if details:
            print(f"   Details: {details}")
        if not success and response_data:
            print(f"   Response: {json.dumps(response_data, indent=2)}")
        print()
    
    async def test_endpoint(self, method: str, endpoint: str, test_name: str,
                           expected_status: int = 200, data: Any = None, 
                           files: Dict[str, Any] = None, headers: Dict[str, str] = None,
                           params: Dict[str, Any] = None) -> bool:
        """Test a single endpoint."""
        start_time = time.time()
        
        try:
            url = f"{self.base_url}{endpoint}"
            
            kwargs = {}
            if headers:
                kwargs['headers'] = headers
            if params:
                kwargs['params'] = params
                
            if files:
                # For file uploads
                form_data = aiohttp.FormData()
                for key, value in files.items():
                    if isinstance(value, tuple):
                        # (filename, content, content_type)
                        form_data.add_field(key, value[1], filename=value[0], content_type=value[2])
                    else:
                        form_data.add_field(key, value)
                if data:
                    for key, value in data.items():
                        form_data.add_field(key, str(value))
                kwargs['data'] = form_data
            elif data:
                if isinstance(data, dict):
                    kwargs['json'] = data
                else:
                    kwargs['data'] = data
            
            async with self.session.request(method, url, **kwargs) as response:
                duration_ms = (time.time() - start_time) * 1000
                response_text = await response.text()
                
                try:
                    response_data = await response.json() if response_text else {}
                except:
                    response_data = {"text": response_text}
                
                success = response.status == expected_status
                details = f"Expected {expected_status}, got {response.status}"
                
                self.log_test_result(
                    test_name=test_name,
                    endpoint=endpoint,
                    method=method,
                    status_code=response.status,
                    success=success,
                    details=details if not success else "",
                    response_data=response_data if not success else None,
                    duration_ms=duration_ms
                )
                
                return success
                
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            self.log_test_result(
                test_name=test_name,
                endpoint=endpoint,
                method=method,
                status_code=0,
                success=False,
                details=f"Exception: {str(e)}",
                duration_ms=duration_ms
            )
            return False
    
    async def run_all_tests(self):
        """Run all endpoint tests."""
        print("🚀 Starting comprehensive API endpoint tests")
        print("=" * 60)
        
        # Test health check first
        await self.test_health_endpoints()
        
        # Test upload endpoints
        await self.test_upload_endpoints()
        
        # Test threads endpoints
        await self.test_threads_endpoints()
        
        # Test workflow endpoints
        await self.test_workflow_endpoints()
        
        # Test resume management endpoints
        await self.test_resume_endpoints()
        
        # Print final summary
        self.print_summary()
    
    async def test_health_endpoints(self):
        """Test health check endpoints."""
        print("🏥 Testing Health Check Endpoints")
        print("-" * 40)
        
        await self.test_endpoint("GET", "/health", "Health Check")
        await self.test_endpoint("GET", "/api/v1/threads/health", "Threads Health Check")
    
    async def test_upload_endpoints(self):
        """Test file upload endpoints."""
        print("📤 Testing Upload Endpoints")
        print("-" * 40)
        
        # Test supported file types
        await self.test_endpoint("GET", "/api/v1/upload/supported-types", "Get Supported File Types")
        
        # Test resume upload with a sample file
        sample_resume = b"John Doe\nSoftware Engineer\nExperience: 5 years Python development"
        files = {
            "file": ("sample_resume.txt", sample_resume, "text/plain")
        }
        await self.test_endpoint("POST", "/api/v1/upload/resume", "Upload Resume", 
                                expected_status=200, files=files, data={"auto_process": "true"})
        
        # Test job description upload
        sample_jd = b"Looking for a Python developer with 3+ years experience"
        files = {
            "file": ("job_description.txt", sample_jd, "text/plain")
        }
        await self.test_endpoint("POST", "/api/v1/upload/job-description", "Upload Job Description",
                                expected_status=200, files=files)
        
        # Test file deletion
        await self.test_endpoint("DELETE", "/api/v1/upload/test-file-id", "Delete File",
                                expected_status=200)
    
    async def test_threads_endpoints(self):
        """Test thread management endpoints."""
        print("🧵 Testing Thread Endpoints")
        print("-" * 40)
        
        # Test list threads
        await self.test_endpoint("GET", "/api/v1/threads", "List Threads",
                                params={"user_id": "test_user"})
        
        # Test create thread
        thread_data = {
            "user_id": "test_user",
            "initial_message": "Hello, I need help optimizing my resume",
            "job_description": "Software Engineer position requiring Python skills",
            "user_preferences": {"style": "modern", "format": "chronological"},
            "workflow_config": {"enable_human_review": True}
        }
        create_response = await self.test_endpoint("POST", "/api/v1/threads", "Create Thread",
                                                  expected_status=201, data=thread_data)
        
        # For subsequent tests, we'll use a sample thread ID
        sample_thread_id = "thread_12345678-1234-1234-1234-123456789abc"
        
        # Test chat with thread
        chat_data = {
            "message": "Can you help me optimize my resume for this job?",
            "command_hint": "analyze",
            "metadata": {"source": "api_test"}
        }
        await self.test_endpoint("POST", f"/api/v1/threads/{sample_thread_id}/chat", 
                                "Chat with Thread", expected_status=200, data=chat_data)
        
        # Test get thread status
        await self.test_endpoint("GET", f"/api/v1/threads/{sample_thread_id}", "Get Thread Status")
        
        # Test confirm thread action
        confirm_data = {
            "action": "approve",
            "feedback": "Looks good to me",
            "modifications": {}
        }
        await self.test_endpoint("POST", f"/api/v1/threads/{sample_thread_id}/confirm",
                                "Confirm Thread Action", data=confirm_data)
        
        # Test export thread result
        await self.test_endpoint("POST", f"/api/v1/threads/{sample_thread_id}/export",
                                "Export Thread Result", params={"format": "json"})
        
        # Test delete thread
        await self.test_endpoint("DELETE", f"/api/v1/threads/{sample_thread_id}",
                                "Delete Thread", expected_status=204)
    
    async def test_workflow_endpoints(self):
        """Test workflow management endpoints."""
        print("⚙️ Testing Workflow Endpoints")
        print("-" * 40)
        
        # Test workflow upload
        sample_resume = b"Jane Smith\nData Scientist\nExperience with ML and Python"
        files = {
            "file": ("resume.txt", sample_resume, "text/plain")
        }
        upload_data = {
            "job_description": "Data Scientist position requiring ML expertise"
        }
        await self.test_endpoint("POST", "/api/v1/workflow/upload", "Workflow Upload",
                                files=files, data=upload_data)
        
        # Test start workflow
        workflow_data = {
            "resume_text": "John Doe\nSoftware Engineer\nPython, React, AWS",
            "job_text": "Full-stack developer position",
            "user_preferences": {"tone": "professional"},
            "auto_apply_patches": False
        }
        await self.test_endpoint("POST", "/api/v1/workflow/start", "Start Workflow",
                                data=workflow_data)
        
        # For subsequent tests, use a sample workflow ID
        sample_workflow_id = "wf_12345678-1234-1234-1234-123456789abc"
        
        # Test get workflow status
        await self.test_endpoint("GET", f"/api/v1/workflow/{sample_workflow_id}",
                                "Get Workflow Status")
        
        # Test pause workflow
        await self.test_endpoint("POST", f"/api/v1/workflow/{sample_workflow_id}/pause",
                                "Pause Workflow")
        
        # Test resume workflow
        await self.test_endpoint("POST", f"/api/v1/workflow/{sample_workflow_id}/resume",
                                "Resume Workflow")
        
        # Test cancel workflow
        await self.test_endpoint("POST", f"/api/v1/workflow/{sample_workflow_id}/cancel",
                                "Cancel Workflow")
        
        # Test apply patch
        patch_data = {
            "patch_id": "patch_123",
            "approved": True,
            "user_comment": "Approved this change"
        }
        await self.test_endpoint("POST", f"/api/v1/workflow/{sample_workflow_id}/apply-patch",
                                "Apply Patch", data=patch_data)
        
        # Test list user workflows
        await self.test_endpoint("GET", "/api/v1/workflow/user/test_user",
                                "List User Workflows", params={"limit": 10, "offset": 0})
    
    async def test_resume_endpoints(self):
        """Test resume management endpoints."""
        print("📄 Testing Resume Management Endpoints")
        print("-" * 40)
        
        # Test list resumes
        await self.test_endpoint("GET", "/api/v1/resume", "List Resumes",
                                params={"limit": 20, "offset": 0})
        
        # Test get specific resume
        sample_resume_id = "resume_12345678-1234-1234-1234-123456789abc"
        await self.test_endpoint("GET", f"/api/v1/resume/{sample_resume_id}",
                                "Get Resume Metadata")
        
        # Test delete resume
        await self.test_endpoint("DELETE", f"/api/v1/resume/{sample_resume_id}",
                                "Delete Resume")
    
    def print_summary(self):
        """Print test results summary."""
        print("=" * 60)
        print("📊 TEST RESULTS SUMMARY")
        print("=" * 60)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results if result["success"])
        failed_tests = total_tests - passed_tests
        
        print(f"Total Tests: {total_tests}")
        print(f"Passed: ✅ {passed_tests}")
        print(f"Failed: ❌ {failed_tests}")
        print(f"Success Rate: {(passed_tests/total_tests*100):.1f}%")
        print()
        
        if failed_tests > 0:
            print("❌ FAILED TESTS:")
            print("-" * 40)
            for result in self.test_results:
                if not result["success"]:
                    print(f"• {result['test_name']}: {result['method']} {result['endpoint']}")
                    print(f"  Status: {result['status_code']}, Details: {result['details']}")
            print()
        
        # Performance summary
        avg_duration = sum(result["duration_ms"] for result in self.test_results) / total_tests
        max_duration = max(result["duration_ms"] for result in self.test_results)
        min_duration = min(result["duration_ms"] for result in self.test_results)
        
        print("⏱️ PERFORMANCE SUMMARY:")
        print("-" * 40)
        print(f"Average Response Time: {avg_duration:.2f}ms")
        print(f"Fastest Response: {min_duration:.2f}ms")
        print(f"Slowest Response: {max_duration:.2f}ms")
        print()
        
        # Save detailed results to file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        results_file = f"api_test_results_{timestamp}.json"
        
        with open(results_file, 'w') as f:
            json.dump(self.test_results, f, indent=2)
        
        print(f"📋 Detailed results saved to: {results_file}")
        print()
        
        if failed_tests == 0:
            print("🎉 ALL TESTS PASSED! Your API is working correctly.")
        else:
            print("⚠️ Some tests failed. Please check the details above and fix the issues.")


async def main():
    """Main test runner."""
    print("Resume AI API Endpoint Tester")
    print("Testing endpoints at http://localhost:8000")
    print()
    
    # Check if server is running
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get("http://localhost:8000/health") as response:
                if response.status != 200:
                    print("❌ Server health check failed. Make sure the server is running at http://localhost:8000")
                    return
                print("✅ Server is running and healthy")
                print()
    except Exception as e:
        print(f"❌ Cannot connect to server at http://localhost:8000")
        print(f"Error: {e}")
        print("\nPlease make sure your Resume AI server is running with:")
        print("  python start.py")
        print("  or")
        print("  uvicorn src.resume_ai.api.app:app --host 0.0.0.0 --port 8000")
        return
    
    # Run comprehensive tests
    async with APITester() as tester:
        await tester.run_all_tests()


if __name__ == "__main__":
    asyncio.run(main())
