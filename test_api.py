#!/usr/bin/env python3
"""
Resume AI API Test Script
========================

Simple script to test the Resume AI API functionality.

Usage:
    python test_api.py                    # Test basic endpoints
    python test_api.py --full             # Run full workflow test
    python test_api.py --upload FILE      # Test file upload
"""

import os
import sys
import json
import asyncio
import argparse
from pathlib import Path

import httpx
import asyncio


class ResumeAITester:
    """Test client for Resume AI API."""
    
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=30.0)
    
    async def test_health_check(self):
        """Test health check endpoint."""
        print("🏥 Testing health check...")
        
        try:
            response = await self.client.get(f"{self.base_url}/health")
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Health check passed")
                print(f"   Status: {data.get('status')}")
                print(f"   Version: {data.get('version')}")
                return True
            else:
                print(f"❌ Health check failed: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Health check error: {e}")
            return False
    
    async def test_workflow_start(self, resume_text=None, job_description=None):
        """Test workflow start endpoint."""
        print("🚀 Testing workflow start...")
        
        if not resume_text:
            resume_text = """
            John Doe
            Software Engineer
            Email: john@example.com
            Phone: +1234567890
            
            Experience:
            Senior Developer at Tech Corp (2020-2023)
            - Developed microservices using Python and Docker
            - Led team of 5 developers
            - Improved system performance by 40%
            
            Education:
            Bachelor of Computer Science
            University of Technology (2016-2020)
            
            Skills:
            Python, JavaScript, React, Node.js, Docker, AWS
            """
        
        if not job_description:
            job_description = """
            Senior Software Engineer Position
            
            Requirements:
            - 3+ years Python development experience
            - Strong React/JavaScript skills
            - Experience with cloud platforms (AWS preferred)
            - Team leadership experience
            """
        
        payload = {
            "resume_text": resume_text,
            "job_text": job_description,
            "user_preferences": {
                "focus": "ats_optimization"
            },
            "workflow_config": {
                "enable_human_review": False,
                "strictness_level": "standard",
                "optimization_focus": ["ats_optimization", "clarity"]
            }
        }
        
        try:
            response = await self.client.post(
                f"{self.base_url}/api/v1/workflow/start",
                json=payload,
                headers={"Authorization": "Bearer test-token"}  # Mock auth for testing
            )
            
            if response.status_code == 200:
                data = response.json()
                workflow_id = data.get("workflow_id")
                print(f"✅ Workflow started successfully")
                print(f"   Workflow ID: {workflow_id}")
                return workflow_id
            else:
                print(f"❌ Workflow start failed: {response.status_code}")
                print(f"   Response: {response.text}")
                return None
                
        except Exception as e:
            print(f"❌ Workflow start error: {e}")
            return None
    
    async def test_workflow_status(self, workflow_id):
        """Test workflow status endpoint."""
        print(f"📊 Testing workflow status for {workflow_id}...")
        
        try:
            response = await self.client.get(
                f"{self.base_url}/api/v1/workflow/{workflow_id}",
                headers={"Authorization": "Bearer test-token"}
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Workflow status retrieved")
                print(f"   Status: {data.get('status')}")
                print(f"   Progress: {data.get('progress_percentage', 0):.1f}%")
                print(f"   Current step: {data.get('current_agent', 'unknown')}")
                return data
            else:
                print(f"❌ Workflow status failed: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"❌ Workflow status error: {e}")
            return None
    
    async def test_file_upload(self, file_path):
        """Test file upload endpoint."""
        print(f"📤 Testing file upload: {file_path}")
        
        if not Path(file_path).exists():
            print(f"❌ File not found: {file_path}")
            return None
        
        try:
            with open(file_path, "rb") as f:
                files = {"file": (Path(file_path).name, f, "application/pdf")}
                data = {"job_description": "Software Engineer position requiring Python skills"}
                
                response = await self.client.post(
                    f"{self.base_url}/api/v1/workflow/upload",
                    files=files,
                    data=data,
                    headers={"Authorization": "Bearer test-token"}
                )
            
            if response.status_code == 200:
                data = response.json()
                workflow_id = data.get("workflow_id")
                print(f"✅ File upload successful")
                print(f"   Workflow ID: {workflow_id}")
                return workflow_id
            else:
                print(f"❌ File upload failed: {response.status_code}")
                print(f"   Response: {response.text}")
                return None
                
        except Exception as e:
            print(f"❌ File upload error: {e}")
            return None
    
    async def test_openai_connection(self):
        """Test OpenAI connection by checking configuration."""
        print("🤖 Testing OpenAI configuration...")
        
        from dotenv import load_dotenv
        load_dotenv()
        
        api_key = os.getenv("OPENAI_API_KEY")
        
        if not api_key or api_key == "sk-your-openai-api-key-here":
            print("❌ OpenAI API key not configured")
            return False
        
        # Test basic OpenAI connection
        try:
            import openai
            client = openai.AsyncOpenAI(api_key=api_key)
            
            response = await client.chat.completions.create(
                model="gpt-4o-mini",  # Use cheaper model for testing
                messages=[{"role": "user", "content": "Hello, this is a test."}],
                max_tokens=10
            )
            
            if response.choices:
                print("✅ OpenAI connection successful")
                print(f"   Model: gpt-4o-mini")
                print(f"   Response: {response.choices[0].message.content[:50]}...")
                return True
            else:
                print("❌ OpenAI connection failed: No response")
                return False
                
        except Exception as e:
            print(f"❌ OpenAI connection error: {e}")
            return False
    
    async def wait_for_workflow_completion(self, workflow_id, max_wait=300):
        """Wait for workflow to complete."""
        print(f"⏳ Waiting for workflow {workflow_id} to complete...")
        
        import time
        start_time = time.time()
        
        while time.time() - start_time < max_wait:
            status_data = await self.test_workflow_status(workflow_id)
            
            if not status_data:
                return False
            
            status = status_data.get("status")
            
            if status == "completed":
                print(f"✅ Workflow completed successfully")
                return True
            elif status == "failed":
                print(f"❌ Workflow failed")
                return False
            
            await asyncio.sleep(5)  # Wait 5 seconds before checking again
        
        print(f"⏰ Workflow timeout after {max_wait} seconds")
        return False
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()


async def main():
    """Main test function."""
    parser = argparse.ArgumentParser(description="Resume AI API Tester")
    parser.add_argument("--base-url", default="http://localhost:8000", help="API base URL")
    parser.add_argument("--full", action="store_true", help="Run full workflow test")
    parser.add_argument("--upload", help="Test file upload with specified file")
    parser.add_argument("--wait", action="store_true", help="Wait for workflow completion")
    
    args = parser.parse_args()
    
    print("🧪 Resume AI API Test Suite")
    print("=" * 50)
    
    tester = ResumeAITester(args.base_url)
    
    try:
        # Basic tests
        health_ok = await tester.test_health_check()
        if not health_ok:
            print("❌ Basic health check failed - is the server running?")
            return 1
        
        # Test OpenAI connection
        openai_ok = await tester.test_openai_connection()
        if not openai_ok:
            print("❌ OpenAI connection failed - check your API key")
            return 1
        
        # File upload test
        if args.upload:
            workflow_id = await tester.test_file_upload(args.upload)
            if workflow_id and args.wait:
                await tester.wait_for_workflow_completion(workflow_id)
        
        # Full workflow test
        elif args.full:
            workflow_id = await tester.test_workflow_start()
            if workflow_id:
                if args.wait:
                    success = await tester.wait_for_workflow_completion(workflow_id)
                    if success:
                        print("🎉 Full workflow test completed successfully!")
                    else:
                        print("❌ Workflow did not complete successfully")
                        return 1
                else:
                    print("💡 Use --wait to wait for workflow completion")
        
        else:
            # Quick test
            workflow_id = await tester.test_workflow_start()
            if workflow_id:
                await tester.test_workflow_status(workflow_id)
        
        print("\n✅ All tests completed!")
        return 0
        
    except KeyboardInterrupt:
        print("\n⏹️  Tests interrupted")
        return 1
    
    finally:
        await tester.close()


if __name__ == "__main__":
    asyncio.run(main())