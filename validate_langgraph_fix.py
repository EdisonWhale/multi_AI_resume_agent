#!/usr/bin/env python3
"""
Validation test for LangGraph + OpenAI integration fixes
Tests the /threads endpoints to verify the simplified integration works
"""

import json
import requests
import time
from datetime import datetime

# API base URL
BASE_URL = "http://localhost:8000"

def test_thread_creation():
    """Test thread creation"""
    print("🔧 Testing thread creation...")
    
    payload = {
        "user_id": "test_user",
        "initial_message": "Hello, this is a test",
        "job_description": "Software Developer position",
        "user_preferences": {"language": "en"},
        "workflow_config": {"test_mode": True}
    }
    
    response = requests.post(f"{BASE_URL}/api/v1/threads", json=payload)
    print(f"Status: {response.status_code}")
    
    if response.status_code == 201:
        data = response.json()
        print(f"✅ Thread created successfully: {data['thread_id']}")
        return data['thread_id']
    else:
        print(f"❌ Thread creation failed: {response.text}")
        return None

def test_chat_message(thread_id):
    """Test sending a chat message"""
    print(f"\n💬 Testing chat with thread {thread_id}...")
    
    payload = {
        "message": "请帮我测试一下系统是否正常工作",
        "metadata": {"test": True}
    }
    
    response = requests.post(f"{BASE_URL}/api/v1/threads/{thread_id}/chat", json=payload)
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Chat response received")
        
        # Check if messages were returned
        messages = data.get("messages", [])
        if messages:
            print(f"📝 AI Response: {messages[-1].get('content', 'No content')[:100]}...")
            return True
        else:
            print("⚠️ No messages in response")
            return False
    else:
        print(f"❌ Chat failed: {response.text}")
        return False

def test_thread_status(thread_id):
    """Test getting thread status"""
    print(f"\n📊 Testing thread status for {thread_id}...")
    
    response = requests.get(f"{BASE_URL}/api/v1/threads/{thread_id}")
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Thread status retrieved: {data.get('current_stage', 'unknown')}")
        return True
    else:
        print(f"❌ Status retrieval failed: {response.text}")
        return False

def test_conversation_health():
    """Test conversation service health"""
    print("\n🏥 Testing conversation service health...")
    
    response = requests.get(f"{BASE_URL}/api/v1/conversation/health")
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Conversation service healthy: {data.get('status')}")
        return True
    else:
        print(f"❌ Conversation health failed: {response.text}")
        return False

def main():
    """Run validation tests"""
    print(f"🚀 Starting LangGraph Integration Validation")
    print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    # Test basic health first
    print("🏥 Testing basic API health...")
    response = requests.get(f"{BASE_URL}/health")
    if response.status_code == 200:
        print("✅ API is running")
    else:
        print("❌ API not responding - aborting tests")
        return
    
    # Test conversation service health
    conv_health = test_conversation_health()
    
    # Test thread creation
    thread_id = test_thread_creation()
    if not thread_id:
        print("❌ Cannot continue without thread")
        return
    
    # Wait a moment for background initialization
    print("\n⏳ Waiting for thread initialization...")
    time.sleep(2)
    
    # Test chat functionality (this tests OpenAI + LangGraph integration)
    chat_success = test_chat_message(thread_id)
    
    # Test status retrieval
    status_success = test_thread_status(thread_id)
    
    # Summary
    print("\n" + "=" * 60)
    print("📋 TEST SUMMARY:")
    print(f"  ✅ API Health: OK")
    print(f"  {'✅' if conv_health else '❌'} Conversation Health: {'OK' if conv_health else 'FAILED'}")
    print(f"  ✅ Thread Creation: OK")
    print(f"  {'✅' if chat_success else '❌'} OpenAI + LangGraph Chat: {'OK' if chat_success else 'FAILED'}")
    print(f"  {'✅' if status_success else '❌'} Thread Status: {'OK' if status_success else 'FAILED'}")
    
    if chat_success:
        print("\n🎉 SUCCESS: OpenAI + LangGraph integration is working correctly!")
    else:
        print("\n⚠️ ISSUES: Some tests failed - check logs for details")

if __name__ == "__main__":
    main()