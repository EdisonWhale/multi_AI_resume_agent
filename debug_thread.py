#!/usr/bin/env python3
"""调试线程创建问题"""

import asyncio
import httpx
import json

async def test_create_thread():
    """测试创建线程"""
    
    async with httpx.AsyncClient() as client:
        response = await client.post("http://localhost:8000/api/v1/threads", json={
            "user_id": "test_user",
            "initial_message": "Hello, I need help with my resume",
            "job_description": None,
            "user_preferences": {"style": "impact", "quantify": True}
        })
        
        print(f"Status: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code != 201:
            print("\n创建线程失败")
        else:
            print("\n线程创建成功!")

if __name__ == "__main__":
    asyncio.run(test_create_thread())