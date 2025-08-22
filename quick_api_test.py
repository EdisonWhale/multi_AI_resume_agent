#!/usr/bin/env python3
"""
Quick Resume AI API Test
快速测试 Resume AI 系统的核心功能

这是一个精简版本的测试工具，专注于验证最重要的功能
"""

import json
import time
import asyncio
import httpx
from datetime import datetime
from typing import Dict, Any, Optional

# 测试配置
API_BASE_URL = "http://localhost:8000"
API_V1_PREFIX = "/api/v1"
TEST_TIMEOUT = 30

class Colors:
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def log(message: str, color: str = ""):
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"{color}[{timestamp}] {message}{Colors.ENDC}")

def success(message: str):
    log(f"✅ {message}", Colors.OKGREEN)

def error(message: str):
    log(f"❌ {message}", Colors.FAIL)

def warning(message: str):
    log(f"⚠️  {message}", Colors.WARNING)

def info(message: str):
    log(f"ℹ️  {message}")

class QuickTester:
    """快速API测试器"""
    
    def __init__(self):
        self.client = httpx.AsyncClient(base_url=API_BASE_URL, timeout=TEST_TIMEOUT)
        self.results = {"passed": 0, "failed": 0, "tests": []}
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()
    
    def test_result(self, name: str, passed: bool, details: str = ""):
        """记录测试结果"""
        if passed:
            self.results["passed"] += 1
            success(f"{name} - {details}")
        else:
            self.results["failed"] += 1
            error(f"{name} - {details}")
        
        self.results["tests"].append({
            "name": name,
            "passed": passed,
            "details": details,
            "timestamp": datetime.now().isoformat()
        })
    
    async def test_basic_health(self):
        """测试基础健康检查"""
        info("测试基础健康检查...")
        
        try:
            response = await self.client.get("/health")
            if response.status_code == 200:
                data = response.json()
                passed = data.get("status") == "healthy"
                details = f"Version: {data.get('version', 'unknown')}"
            else:
                passed = False
                details = f"HTTP {response.status_code}"
            
            self.test_result("Health Check", passed, details)
            return passed
            
        except Exception as e:
            self.test_result("Health Check", False, str(e))
            return False
    
    async def test_create_thread(self):
        """测试创建线程"""
        info("测试创建对话线程...")
        
        try:
            data = {
                "user_id": "quick_test_user",
                "initial_message": "Hi, I need help with my resume",
                "user_preferences": {"style": "impact"}
            }
            
            response = await self.client.post(f"{API_V1_PREFIX}/threads", json=data)
            
            if response.status_code == 201:
                result = response.json()
                thread_id = result.get("thread_id")
                passed = bool(thread_id)
                details = f"Thread ID: {thread_id}"
                
                if passed:
                    # 保存线程ID用于后续测试
                    self.thread_id = thread_id
            else:
                passed = False
                details = f"HTTP {response.status_code}: {response.text[:100]}"
            
            self.test_result("Create Thread", passed, details)
            return passed
            
        except Exception as e:
            self.test_result("Create Thread", False, str(e))
            return False
    
    async def test_thread_chat(self):
        """测试线程聊天"""
        if not hasattr(self, 'thread_id'):
            self.test_result("Thread Chat", False, "No thread ID available")
            return False
        
        info("测试线程聊天功能...")
        
        # 等待线程初始化
        await asyncio.sleep(2)
        
        try:
            data = {
                "message": "I'm a software engineer with 3 years experience. Can you help me improve my resume?"
            }
            
            response = await self.client.post(
                f"{API_V1_PREFIX}/threads/{self.thread_id}/chat",
                json=data
            )
            
            if response.status_code == 200:
                result = response.json()
                messages = result.get("messages", [])
                current_stage = result.get("current_stage")
                passed = len(messages) > 0 or current_stage is not None
                details = f"Stage: {current_stage}, Messages: {len(messages)}"
                
                if messages:
                    info(f"AI回复预览: {str(messages[0])[:100]}...")
                    
            else:
                passed = False
                details = f"HTTP {response.status_code}: {response.text[:100]}"
            
            self.test_result("Thread Chat", passed, details)
            return passed
            
        except Exception as e:
            self.test_result("Thread Chat", False, str(e))
            return False
    
    async def test_conversation_start(self):
        """测试传统对话系统"""
        info("测试传统对话系统...")
        
        try:
            data = {
                "user_id": "quick_test_conversation",
                "workflow_type": "resume_optimization",
                "user_preferences": {"style": "impact"}
            }
            
            response = await self.client.post(f"{API_V1_PREFIX}/conversation/start", json=data)
            
            if response.status_code == 200:
                result = response.json()
                conversation_id = result.get("thread_id")
                passed = bool(conversation_id)
                details = f"Conversation ID: {conversation_id}"
                
                if passed:
                    self.conversation_id = conversation_id
                    
            else:
                passed = False
                details = f"HTTP {response.status_code}: {response.text[:100]}"
            
            self.test_result("Start Conversation", passed, details)
            return passed
            
        except Exception as e:
            self.test_result("Start Conversation", False, str(e))
            return False
    
    async def test_conversation_message(self):
        """测试对话消息"""
        if not hasattr(self, 'conversation_id'):
            self.test_result("Conversation Message", False, "No conversation ID available")
            return False
        
        info("测试发送对话消息...")
        
        try:
            data = {
                "content": "Hello! I need help optimizing my resume for a tech job.",
                "message_type": "text"
            }
            
            response = await self.client.post(
                f"{API_V1_PREFIX}/conversation/{self.conversation_id}/message",
                json=data
            )
            
            if response.status_code == 200:
                result = response.json()
                assistant_messages = result.get("assistant_messages", [])
                passed = len(assistant_messages) > 0
                details = f"Got {len(assistant_messages)} assistant messages"
                
                if assistant_messages:
                    info(f"AI回复预览: {str(assistant_messages[0])[:100]}...")
                    
            else:
                passed = False
                details = f"HTTP {response.status_code}: {response.text[:100]}"
            
            self.test_result("Conversation Message", passed, details)
            return passed
            
        except Exception as e:
            self.test_result("Conversation Message", False, str(e))
            return False
    
    async def test_file_upload(self):
        """测试文件上传 - 使用threads系统"""
        if not hasattr(self, 'thread_id'):
            self.test_result("File Upload", False, "No thread ID available")
            return False
        
        info("测试文件上传功能...")
        
        try:
            # 创建测试简历内容
            resume_content = """
John Doe
Software Engineer

Experience:
- Software Developer at TechCorp (2021-2024)
  - Developed web applications using Python and JavaScript
  - Worked with databases and APIs
  - Collaborated with team members

Education:
- Computer Science Degree
- University of Technology (2017-2021)

Skills:
- Python, JavaScript, React
- PostgreSQL, MongoDB
- Git, Docker
""".strip()
            
            files = {
                "file": ("test_resume.txt", resume_content.encode(), "text/plain")
            }
            data = {
                "message": "Here is my resume for analysis"
            }
            
            # 转换为bytes并计算大小
            content_bytes = resume_content.encode('utf-8')
            
            response = await self.client.post(
                f"{API_V1_PREFIX}/threads/{self.thread_id}/chat",
                json={
                    "message": data["message"],
                    "attachments": [
                        {
                            "filename": "test_resume.txt",
                            "content_type": "text/plain",
                            "size_bytes": len(content_bytes),
                            "content": content_bytes.decode('utf-8'),  # 直接使用文本内容
                            "metadata": {"type": "resume", "format": "text"}
                        }
                    ]
                }
            )
            
            if response.status_code == 200:
                result = response.json()
                messages = result.get("messages", [])
                passed = len(messages) > 0
                details = f"Messages: {len(messages)}, Attachments: 1"
                
                if messages:
                    info(f"文件分析回复: {str(messages[0])[:100]}...")
                    
            else:
                passed = False
                details = f"HTTP {response.status_code}: {response.text[:100]}"
            
            self.test_result("File Upload", passed, details)
            return passed
            
        except Exception as e:
            self.test_result("File Upload", False, str(e))
            return False
    
    async def run_quick_tests(self):
        """运行快速测试套件"""
        print(f"\n{Colors.BOLD}🚀 Resume AI 快速API测试{Colors.ENDC}")
        print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"🌐 {API_BASE_URL}")
        print("="*50)
        
        start_time = time.time()
        
        # 运行核心测试 - 统一使用threads架构
        await self.test_basic_health()
        await self.test_create_thread() 
        await self.test_thread_chat()
        await self.test_file_upload()
        
        # 计算结果
        duration = time.time() - start_time
        total = self.results["passed"] + self.results["failed"]
        success_rate = (self.results["passed"] / total * 100) if total > 0 else 0
        
        # 输出摘要
        print("\n" + "="*50)
        print(f"{Colors.BOLD}测试摘要{Colors.ENDC}")
        print(f"总测试: {total}")
        print(f"{Colors.OKGREEN}通过: {self.results['passed']}{Colors.ENDC}")
        print(f"{Colors.FAIL}失败: {self.results['failed']}{Colors.ENDC}")
        print(f"成功率: {success_rate:.1f}%")
        print(f"耗时: {duration:.2f}秒")
        
        # 状态评估
        if success_rate >= 80:
            success("🎉 系统状态良好！")
        elif success_rate >= 60:
            warning("⚠️  系统基本可用，存在一些问题")
        else:
            error("🚨 系统存在严重问题")
        
        print("="*50)
        
        # 保存结果
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"quick_test_results_{timestamp}.json"
        with open(filename, "w", encoding="utf-8") as f:
            json.dump({
                "summary": {
                    "total": total,
                    "passed": self.results["passed"],
                    "failed": self.results["failed"],
                    "success_rate": success_rate,
                    "duration_seconds": duration
                },
                "tests": self.results["tests"]
            }, f, indent=2, ensure_ascii=False)
        
        info(f"结果已保存到: {filename}")

async def main():
    """主函数"""
    print("Resume AI 快速测试工具")
    print("检查API连接...")
    
    # 检查连接
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{API_BASE_URL}/health", timeout=5)
            if response.status_code != 200:
                error(f"API无法访问: {API_BASE_URL}")
                error("请确保运行 'make dev' 启动服务")
                return
    except Exception as e:
        error(f"连接失败: {e}")
        error("请确保运行 'make dev' 启动服务")
        return
    
    success("API连接成功!")
    
    # 运行测试
    async with QuickTester() as tester:
        await tester.run_quick_tests()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        error("测试中断")
    except Exception as e:
        error(f"测试错误: {e}")
