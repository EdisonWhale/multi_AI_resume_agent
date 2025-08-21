#!/usr/bin/env python3
"""
Simple Manual Test for Resume AI Basic Functions
只测试最基本的API功能，不涉及复杂的工作流
"""

import httpx
import json
import asyncio

API_BASE_URL = "http://localhost:8000"

async def test_basic_functions():
    """测试基本的API功能"""
    
    async with httpx.AsyncClient(base_url=API_BASE_URL, timeout=30) as client:
        
        print("1. 测试健康检查...")
        try:
            response = await client.get("/health")
            print(f"   Health: {response.status_code} - {response.json()}")
        except Exception as e:
            print(f"   Health 错误: {e}")
        
        print("\n2. 测试获取线程列表...")
        try:
            response = await client.get("/api/v1/threads?user_id=test_user")
            print(f"   Threads: {response.status_code} - {response.json()}")
        except Exception as e:
            print(f"   Threads 错误: {e}")
        
        print("\n3. 测试创建线程...")
        try:
            data = {
                "user_id": "simple_test_user",
                "initial_message": "Hello, test thread"
            }
            response = await client.post("/api/v1/threads", json=data)
            result = response.json()
            print(f"   Create Thread: {response.status_code}")
            
            if response.status_code == 201:
                thread_id = result.get("thread_id")
                print(f"   Thread ID: {thread_id}")
                
                print("\n4. 测试获取线程状态...")
                try:
                    response = await client.get(f"/api/v1/threads/{thread_id}")
                    print(f"   Thread Status: {response.status_code}")
                    if response.status_code == 200:
                        status_data = response.json()
                        print(f"   Current Stage: {status_data.get('current_stage')}")
                        print(f"   Progress: {status_data.get('progress_percentage')}%")
                except Exception as e:
                    print(f"   Thread Status 错误: {e}")
                
            else:
                print(f"   创建失败: {result}")
        except Exception as e:
            print(f"   Create Thread 错误: {e}")
        
        print("\n5. 测试启动对话...")
        try:
            data = {
                "user_id": "simple_conversation_user",
                "workflow_type": "resume_optimization"
            }
            response = await client.post("/api/v1/conversation/start", json=data)
            result = response.json()
            print(f"   Start Conversation: {response.status_code}")
            
            if response.status_code == 200:
                conv_id = result.get("thread_id")
                print(f"   Conversation ID: {conv_id}")
                
                print("\n6. 测试获取对话状态...")
                try:
                    response = await client.get(f"/api/v1/conversation/{conv_id}/status")
                    print(f"   Conversation Status: {response.status_code}")
                    if response.status_code == 200:
                        status = response.json()
                        print(f"   Stage: {status.get('current_stage')}")
                        print(f"   Waiting for user: {status.get('waiting_for_user')}")
                except Exception as e:
                    print(f"   Conversation Status 错误: {e}")
            else:
                print(f"   启动失败: {result}")
        except Exception as e:
            print(f"   Start Conversation 错误: {e}")
        
        print("\n7. 测试文档访问...")
        try:
            response = await client.get("/docs")
            print(f"   API Docs: {response.status_code}")
        except Exception as e:
            print(f"   API Docs 错误: {e}")

if __name__ == "__main__":
    print("Resume AI 简单功能测试")
    print("=" * 40)
    
    try:
        asyncio.run(test_basic_functions())
    except Exception as e:
        print(f"测试错误: {e}")
    
    print("\n测试完成!")
