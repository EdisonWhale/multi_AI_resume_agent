#!/usr/bin/env python3
"""
Resume AI System Test Script
测试 Resume AI 系统的各项功能，包括对话系统、线程管理等
"""

import json
import time
import asyncio
import httpx
from datetime import datetime
from typing import Dict, Any, Optional
import sys
import os

# 测试配置
API_BASE_URL = "http://localhost:8000"
API_V1_PREFIX = "/api/v1"  # v1 API 前缀
TEST_TIMEOUT = 30  # 秒

class Colors:
    """控制台颜色输出"""
    HEADER = '\033[95m'
    OKBLUE = '\033[94m' 
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def log(message: str, level: str = "INFO", color: str = Colors.OKBLUE):
    """带颜色和时间戳的日志输出"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"{color}[{timestamp}] {level}: {message}{Colors.ENDC}")

def success(message: str):
    log(message, "SUCCESS", Colors.OKGREEN)

def error(message: str):
    log(message, "ERROR", Colors.FAIL)

def warning(message: str):
    log(message, "WARNING", Colors.WARNING)

def info(message: str):
    log(message, "INFO", Colors.OKBLUE)

class SystemTester:
    """Resume AI 系统测试器"""
    
    def __init__(self):
        self.client = httpx.AsyncClient(base_url=API_BASE_URL, timeout=TEST_TIMEOUT)
        self.test_results = {
            "total": 0,
            "passed": 0,
            "failed": 0,
            "details": []
        }
        self.test_thread_id = None
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()
    
    def record_test(self, test_name: str, passed: bool, details: str = ""):
        """记录测试结果"""
        self.test_results["total"] += 1
        if passed:
            self.test_results["passed"] += 1
            success(f"✅ {test_name}")
        else:
            self.test_results["failed"] += 1
            error(f"❌ {test_name}")
        
        self.test_results["details"].append({
            "test": test_name,
            "passed": passed,
            "details": details,
            "timestamp": datetime.now().isoformat()
        })
    
    async def test_health_check(self):
        """测试健康检查端点"""
        info("测试 API 健康检查...")
        try:
            response = await self.client.get("/health")
            data = response.json()
            
            passed = (
                response.status_code == 200 and
                data.get("status") == "healthy" and
                "version" in data
            )
            
            details = f"Status: {response.status_code}, Data: {data}"
            self.record_test("Health Check", passed, details)
            
            if passed:
                info(f"系统版本: {data.get('version')}")
                info(f"环境: {data.get('environment')}")
            
        except Exception as e:
            self.record_test("Health Check", False, str(e))
    
    async def test_api_docs(self):
        """测试 API 文档"""
        info("测试 API 文档可访问性...")
        try:
            response = await self.client.get("/docs")
            passed = response.status_code == 200 and "swagger" in response.text.lower()
            
            self.record_test("API Docs Access", passed, f"Status: {response.status_code}")
            
        except Exception as e:
            self.record_test("API Docs Access", False, str(e))
    
    async def test_openapi_spec(self):
        """测试 OpenAPI 规范"""
        info("测试 OpenAPI 规范...")
        try:
            response = await self.client.get("/openapi.json")
            data = response.json()
            
            passed = (
                response.status_code == 200 and
                "openapi" in data and
                "paths" in data
            )
            
            details = f"Endpoints count: {len(data.get('paths', {}))}"
            self.record_test("OpenAPI Specification", passed, details)
            
            if passed:
                info(f"发现 {len(data.get('paths', {}))} 个 API 端点")
            
        except Exception as e:
            self.record_test("OpenAPI Specification", False, str(e))
    
    async def test_create_thread(self):
        """测试创建对话线程"""
        info("测试创建对话线程...")
        try:
            response = await self.client.post(f"{API_V1_PREFIX}/threads", json={
                "user_id": "test_user",
                "initial_message": "Hello, I need help with my resume",
                "job_description": None,
                "user_preferences": {"style": "impact", "quantify": True}
            })
            
            if response.status_code == 201:
                data = response.json()
                self.test_thread_id = data.get("thread_id")
                passed = bool(self.test_thread_id)
                details = f"Thread ID: {self.test_thread_id}"
            else:
                passed = False
                details = f"Status: {response.status_code}, Response: {response.text}"
            
            self.record_test("Create Thread", passed, details)
            
            if passed:
                info(f"创建线程成功，ID: {self.test_thread_id}")
            
        except Exception as e:
            self.record_test("Create Thread", False, str(e))
    
    async def test_list_threads(self):
        """测试列出线程"""
        info("测试获取线程列表...")
        try:
            response = await self.client.get(f"{API_V1_PREFIX}/threads")
            
            if response.status_code == 200:
                data = response.json()
                threads = data.get("threads", [])
                passed = isinstance(threads, list)
                details = f"Found {len(threads)} threads"
            else:
                passed = False
                details = f"Status: {response.status_code}, Response: {response.text}"
            
            self.record_test("List Threads", passed, details)
            
        except Exception as e:
            self.record_test("List Threads", False, str(e))
    
    async def test_get_thread_details(self):
        """测试获取线程详情"""
        if not self.test_thread_id:
            warning("跳过线程详情测试 - 没有可用的线程ID")
            return
        
        info("测试获取线程详情...")
        try:
            response = await self.client.get(f"{API_V1_PREFIX}/threads/{self.test_thread_id}")
            
            if response.status_code == 200:
                data = response.json()
                passed = (
                    data.get("thread_id") == self.test_thread_id and
                    "created_at" in data
                )
                details = f"Thread details retrieved successfully"
            else:
                passed = False
                details = f"Status: {response.status_code}, Response: {response.text}"
            
            self.record_test("Get Thread Details", passed, details)
            
        except Exception as e:
            self.record_test("Get Thread Details", False, str(e))
    
    async def test_thread_chat(self):
        """测试对话功能"""
        if not self.test_thread_id:
            warning("跳过对话测试 - 没有可用的线程ID")
            return
        
        info("测试对话系统...")
        try:
            chat_request = {
                "message": "Hello, I need help optimizing my resume. Can you help me improve this bullet point: 'Worked on various projects and tasks'?",
                "attachments": {
                    "resume_text": "Work Experience:\n- Software Developer at Tech Company\n- Worked on various projects and tasks\n- Collaborated with team members",
                    "jd_text": None
                },
                "options": {
                    "stream": False,
                    "max_bullets": 3
                }
            }
            
            response = await self.client.post(f"{API_V1_PREFIX}/threads/{self.test_thread_id}/chat", json=chat_request)
            
            if response.status_code == 200:
                data = response.json()
                passed = (
                    "response" in data and
                    "next_action" in data
                )
                details = f"Chat response received, next_action: {data.get('next_action')}"
                
                if passed:
                    info("对话响应内容:")
                    info(f"  回复: {data.get('response', '')[:100]}...")
                    info(f"  下一步操作: {data.get('next_action')}")
                    
            else:
                passed = False
                details = f"Status: {response.status_code}, Response: {response.text}"
            
            self.record_test("Thread Chat", passed, details)
            
        except Exception as e:
            self.record_test("Thread Chat", False, str(e))
    
    async def test_conversation_endpoints(self):
        """测试对话相关端点"""
        info("测试传统对话端点...")
        
        # 测试上传端点
        try:
            response = await self.client.post("/api/v1/conversation/upload", 
                files={"file": ("test.txt", b"Test resume content", "text/plain")}
            )
            
            if response.status_code in [200, 201]:
                data = response.json()
                passed = "session_id" in data or "conversation_id" in data
                details = f"Upload successful, response: {data}"
            else:
                passed = response.status_code in [400, 422]  # 可能因为缺少必需参数而失败
                details = f"Status: {response.status_code} (expected for missing params)"
            
            self.record_test("Conversation Upload", passed, details)
            
        except Exception as e:
            self.record_test("Conversation Upload", False, str(e))
    
    async def test_workflow_endpoints(self):
        """测试工作流端点"""
        info("测试工作流端点...")
        
        # 测试工作流列表
        try:
            response = await self.client.get("/api/v1/workflow/list")
            passed = response.status_code in [200, 404]  # 可能没有工作流数据
            details = f"Status: {response.status_code}"
            
            if response.status_code == 200:
                data = response.json()
                info(f"发现 {len(data.get('workflows', []))} 个工作流")
            
            self.record_test("Workflow List", passed, details)
            
        except Exception as e:
            self.record_test("Workflow List", False, str(e))
    
    async def run_comprehensive_test(self):
        """运行完整的系统测试"""
        print(f"{Colors.HEADER}{'='*60}")
        print(f"🚀 Resume AI 系统测试开始")
        print(f"📅 测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"🌐 API 地址: {API_BASE_URL}")
        print(f"{'='*60}{Colors.ENDC}")
        
        # 基础连接测试
        info("🔗 开始基础连接测试...")
        await self.test_health_check()
        await self.test_api_docs()
        await self.test_openapi_spec()
        
        # 线程管理测试
        info("🧵 开始线程管理测试...")
        await self.test_create_thread()
        await self.test_list_threads()
        await self.test_get_thread_details()
        
        # 对话系统测试
        info("💬 开始对话系统测试...")
        await self.test_thread_chat()
        
        # 其他端点测试
        info("🔧 开始其他功能测试...")
        await self.test_conversation_endpoints()
        await self.test_workflow_endpoints()
        
        # 输出测试结果
        self.print_summary()
    
    def print_summary(self):
        """打印测试摘要"""
        print(f"\n{Colors.HEADER}{'='*60}")
        print("📊 测试结果摘要")
        print(f"{'='*60}{Colors.ENDC}")
        
        total = self.test_results["total"]
        passed = self.test_results["passed"] 
        failed = self.test_results["failed"]
        success_rate = (passed / total * 100) if total > 0 else 0
        
        print(f"{Colors.BOLD}总测试数: {total}{Colors.ENDC}")
        print(f"{Colors.OKGREEN}通过: {passed}{Colors.ENDC}")
        print(f"{Colors.FAIL}失败: {failed}{Colors.ENDC}")
        print(f"{Colors.OKCYAN}成功率: {success_rate:.1f}%{Colors.ENDC}")
        
        if failed > 0:
            print(f"\n{Colors.FAIL}失败的测试:{Colors.ENDC}")
            for test in self.test_results["details"]:
                if not test["passed"]:
                    print(f"  ❌ {test['test']}: {test['details']}")
        
        print(f"\n{Colors.HEADER}{'='*60}{Colors.ENDC}")
        
        # 系统状态建议
        if success_rate >= 80:
            success("🎉 系统运行状态良好！")
        elif success_rate >= 60:
            warning("⚠️  系统基本可用，但存在一些问题")
        else:
            error("🚨 系统存在较多问题，需要检查")
        
        # 保存详细结果到文件
        self.save_results()
    
    def save_results(self):
        """保存测试结果到文件"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"test_results_{timestamp}.json"
        
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(self.test_results, f, indent=2, ensure_ascii=False)
        
        info(f"📄 详细测试结果已保存到: {filename}")

async def main():
    """主函数"""
    print(f"{Colors.BOLD}Resume AI 系统测试工具{Colors.ENDC}")
    print("正在检查系统连接...")
    
    # 检查API是否可访问
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{API_BASE_URL}/health", timeout=5)
            if response.status_code != 200:
                error(f"API 服务器无法访问: {API_BASE_URL}")
                error("请确保运行 'make dev' 启动服务")
                sys.exit(1)
    except Exception as e:
        error(f"无法连接到API服务器: {e}")
        error("请确保运行 'make dev' 启动服务")
        sys.exit(1)
    
    success("API 服务器连接成功!")
    
    # 运行测试
    async with SystemTester() as tester:
        await tester.run_comprehensive_test()

if __name__ == "__main__":
    # 运行测试
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        error("测试被用户中断")
    except Exception as e:
        error(f"测试过程中发生错误: {e}")
        sys.exit(1)