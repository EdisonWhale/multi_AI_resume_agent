#!/usr/bin/env python3
"""
Comprehensive Resume AI API Test Tool
全面测试 Resume AI 系统的所有功能，包括真正的对话交互

Features:
- 测试所有API端点
- 真实对话流程测试
- 文件上传和处理测试
- 错误场景和边界条件测试
- 性能和并发测试
"""

import json
import time
import asyncio
import httpx
import io
import random
import concurrent.futures
from datetime import datetime
from typing import Dict, Any, Optional, List
import sys
import os
from pathlib import Path

# 测试配置
API_BASE_URL = "http://localhost:8000"
API_V1_PREFIX = "/api/v1"
TEST_TIMEOUT = 60  # 增加超时时间
MAX_RETRIES = 3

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

def progress(message: str):
    log(message, "PROGRESS", Colors.OKCYAN)

class ComprehensiveAPITester:
    """全面的API测试器"""
    
    def __init__(self):
        self.client = httpx.AsyncClient(base_url=API_BASE_URL, timeout=TEST_TIMEOUT)
        self.test_results = {
            "timestamp": datetime.now().isoformat(),
            "total": 0,
            "passed": 0,
            "failed": 0,
            "skipped": 0,
            "categories": {},
            "details": [],
            "performance": {},
            "conversation_logs": []
        }
        self.test_thread_id = None
        self.test_conversation_id = None
        self.test_workflow_id = None
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()
    
    def record_test(self, test_name: str, category: str, passed: bool, details: str = "", duration_ms: float = 0):
        """记录测试结果"""
        self.test_results["total"] += 1
        if passed:
            self.test_results["passed"] += 1
            success(f"✅ {test_name}")
        else:
            self.test_results["failed"] += 1
            error(f"❌ {test_name}")
        
        # 按类别统计
        if category not in self.test_results["categories"]:
            self.test_results["categories"][category] = {"passed": 0, "failed": 0}
        
        if passed:
            self.test_results["categories"][category]["passed"] += 1
        else:
            self.test_results["categories"][category]["failed"] += 1
        
        self.test_results["details"].append({
            "test": test_name,
            "category": category,
            "passed": passed,
            "details": details,
            "duration_ms": duration_ms,
            "timestamp": datetime.now().isoformat()
        })
    
    def skip_test(self, test_name: str, category: str, reason: str):
        """跳过测试"""
        self.test_results["total"] += 1
        self.test_results["skipped"] += 1
        warning(f"⏭️  {test_name} - 跳过: {reason}")
        
        self.test_results["details"].append({
            "test": test_name,
            "category": category,
            "passed": None,
            "details": f"Skipped: {reason}",
            "duration_ms": 0,
            "timestamp": datetime.now().isoformat()
        })

    async def test_basic_health_checks(self):
        """测试基础健康检查"""
        category = "basic_health"
        info("🏥 开始基础健康检查测试...")
        
        # 1. 主健康检查
        start_time = time.time()
        try:
            response = await self.client.get("/health")
            duration = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                passed = (
                    data.get("status") == "healthy" and
                    "version" in data
                )
                details = f"Status: {response.status_code}, Version: {data.get('version')}"
            else:
                passed = False
                details = f"Status: {response.status_code}, Response: {response.text}"
            
            self.record_test("Main Health Check", category, passed, details, duration)
            
        except Exception as e:
            self.record_test("Main Health Check", category, False, str(e))
        
        # 2. API文档访问
        start_time = time.time()
        try:
            response = await self.client.get("/docs")
            duration = (time.time() - start_time) * 1000
            passed = response.status_code == 200
            self.record_test("API Docs Access", category, passed, f"Status: {response.status_code}", duration)
        except Exception as e:
            self.record_test("API Docs Access", category, False, str(e))
        
        # 3. OpenAPI规范
        start_time = time.time()
        try:
            response = await self.client.get("/openapi.json")
            duration = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                passed = "openapi" in data and "paths" in data
                endpoints_count = len(data.get("paths", {}))
                details = f"Found {endpoints_count} endpoints"
                info(f"发现 {endpoints_count} 个API端点")
            else:
                passed = False
                details = f"Status: {response.status_code}"
            
            self.record_test("OpenAPI Specification", category, passed, details, duration)
        except Exception as e:
            self.record_test("OpenAPI Specification", category, False, str(e))

    async def test_conversation_system(self):
        """测试传统对话系统"""
        category = "conversation"
        info("💬 开始测试传统对话系统...")
        
        # 1. 启动对话
        start_time = time.time()
        try:
            request_data = {
                "user_id": "test_user_conversation",
                "job_description": "Senior Software Engineer position at tech company",
                "user_preferences": {"style": "impact", "quantify": True},
                "workflow_type": "resume_optimization",
                "auto_apply_patches": False
            }
            
            response = await self.client.post(f"{API_V1_PREFIX}/conversation/start", json=request_data)
            duration = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                self.test_conversation_id = data.get("thread_id")
                passed = bool(self.test_conversation_id)
                details = f"Conversation ID: {self.test_conversation_id}"
                
                if passed:
                    self.test_results["conversation_logs"].append({
                        "action": "start_conversation",
                        "conversation_id": self.test_conversation_id,
                        "timestamp": datetime.now().isoformat(),
                        "response": data
                    })
            else:
                passed = False
                details = f"Status: {response.status_code}, Response: {response.text}"
            
            self.record_test("Start Conversation", category, passed, details, duration)
            
        except Exception as e:
            self.record_test("Start Conversation", category, False, str(e))
        
        if not self.test_conversation_id:
            warning("无法进行后续对话测试 - 对话创建失败")
            return
        
        # 2. 发送文本消息
        start_time = time.time()
        try:
            message_data = {
                "content": "你好！我需要优化我的简历。我是一名软件工程师，有3年工作经验。",
                "message_type": "text",
                "metadata": {"test": True}
            }
            
            response = await self.client.post(
                f"{API_V1_PREFIX}/conversation/{self.test_conversation_id}/message", 
                json=message_data
            )
            duration = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                passed = "assistant_messages" in data
                details = f"Got {len(data.get('assistant_messages', []))} assistant messages"
                
                # 记录对话日志
                self.test_results["conversation_logs"].append({
                    "action": "send_message",
                    "conversation_id": self.test_conversation_id,
                    "message": message_data["content"],
                    "timestamp": datetime.now().isoformat(),
                    "response": data
                })
                
                if data.get("assistant_messages"):
                    info("AI回复:")
                    for msg in data["assistant_messages"]:
                        content = msg.get("content", "")[:200]
                        info(f"  {content}...")
                
            else:
                passed = False
                details = f"Status: {response.status_code}, Response: {response.text}"
            
            self.record_test("Send Text Message", category, passed, details, duration)
            
        except Exception as e:
            self.record_test("Send Text Message", category, False, str(e))
        
        # 3. 上传简历文件
        start_time = time.time()
        try:
            # 创建测试简历文件
            test_resume_content = """
John Doe
Software Engineer

Experience:
- Software Developer at Tech Company (2021-2024)
  - Worked on various projects and developed applications
  - Used Python, JavaScript, and React
  - Collaborated with team members

Education:
- Bachelor's Degree in Computer Science
- University of Technology (2017-2021)

Skills:
- Programming: Python, JavaScript, React, Node.js
- Databases: PostgreSQL, MongoDB
- Tools: Git, Docker, AWS
""".strip()
            
            files = {"file": ("test_resume.txt", test_resume_content.encode(), "text/plain")}
            data = {"message": "这是我的简历，请帮我分析和优化"}
            
            response = await self.client.post(
                f"{API_V1_PREFIX}/conversation/{self.test_conversation_id}/upload",
                files=files,
                data=data
            )
            duration = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                response_data = response.json()
                passed = "assistant_messages" in response_data
                details = f"File uploaded, got {len(response_data.get('assistant_messages', []))} responses"
                
                # 记录对话日志
                self.test_results["conversation_logs"].append({
                    "action": "upload_file",
                    "conversation_id": self.test_conversation_id,
                    "filename": "test_resume.txt",
                    "timestamp": datetime.now().isoformat(),
                    "response": response_data
                })
                
                if response_data.get("assistant_messages"):
                    info("文件上传后AI回复:")
                    for msg in response_data["assistant_messages"]:
                        content = msg.get("content", "")[:200]
                        info(f"  {content}...")
                
            else:
                passed = False
                details = f"Status: {response.status_code}, Response: {response.text}"
            
            self.record_test("Upload Resume File", category, passed, details, duration)
            
        except Exception as e:
            self.record_test("Upload Resume File", category, False, str(e))
        
        # 4. 获取对话状态
        start_time = time.time()
        try:
            response = await self.client.get(f"{API_V1_PREFIX}/conversation/{self.test_conversation_id}/status")
            duration = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                passed = "current_stage" in data and "recent_messages" in data
                details = f"Stage: {data.get('current_stage')}, Progress: {data.get('progress_percentage', 0)}%"
            else:
                passed = False
                details = f"Status: {response.status_code}, Response: {response.text}"
            
            self.record_test("Get Conversation Status", category, passed, details, duration)
            
        except Exception as e:
            self.record_test("Get Conversation Status", category, False, str(e))
        
        # 5. 获取对话历史
        start_time = time.time()
        try:
            response = await self.client.get(f"{API_V1_PREFIX}/conversation/{self.test_conversation_id}/messages")
            duration = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                passed = "messages" in data
                message_count = len(data.get("messages", []))
                details = f"Retrieved {message_count} messages"
                info(f"对话历史包含 {message_count} 条消息")
            else:
                passed = False
                details = f"Status: {response.status_code}, Response: {response.text}"
            
            self.record_test("Get Conversation Messages", category, passed, details, duration)
            
        except Exception as e:
            self.record_test("Get Conversation Messages", category, False, str(e))

    async def test_threads_system(self):
        """测试v1.2线程系统"""
        category = "threads"
        info("🧵 开始测试v1.2线程系统...")
        
        # 1. 创建线程
        start_time = time.time()
        try:
            request_data = {
                "user_id": "test_user_threads",
                "initial_message": "Hello! I need help optimizing my resume for a senior developer position.",
                "job_description": "Senior Software Developer role at innovative tech startup",
                "user_preferences": {"style": "impact", "quantify": True},
                "workflow_config": {"enable_ats": True, "enable_hr_feedback": True}
            }
            
            response = await self.client.post(f"{API_V1_PREFIX}/threads", json=request_data)
            duration = (time.time() - start_time) * 1000
            
            if response.status_code == 201:
                data = response.json()
                self.test_thread_id = data.get("thread_id")
                passed = bool(self.test_thread_id)
                details = f"Thread ID: {self.test_thread_id}"
                
                if passed:
                    info(f"创建线程成功: {self.test_thread_id}")
                    info(f"Chat端点: {data.get('data', {}).get('chat_endpoint')}")
            else:
                passed = False
                details = f"Status: {response.status_code}, Response: {response.text}"
            
            self.record_test("Create Thread", category, passed, details, duration)
            
        except Exception as e:
            self.record_test("Create Thread", category, False, str(e))
        
        if not self.test_thread_id:
            warning("无法进行后续线程测试 - 线程创建失败")
            return
        
        # 等待一下让后台任务完成
        await asyncio.sleep(2)
        
        # 2. 发送聊天消息
        start_time = time.time()
        try:
            chat_data = {
                "message": "我想优化我的简历。我有5年Python开发经验，熟悉Django、FastAPI等框架。",
                "command_hint": "resume_analysis",
                "metadata": {"experience_years": 5, "frameworks": ["Django", "FastAPI"]}
            }
            
            response = await self.client.post(
                f"{API_V1_PREFIX}/threads/{self.test_thread_id}/chat",
                json=chat_data
            )
            duration = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                passed = "messages" in data
                details = f"Got {len(data.get('messages', []))} messages, Stage: {data.get('current_stage')}"
                
                if data.get("messages"):
                    info("线程回复:")
                    for msg in data["messages"]:
                        content = str(msg.get("content", ""))[:200]
                        info(f"  {content}...")
                
            else:
                passed = False
                details = f"Status: {response.status_code}, Response: {response.text}"
            
            self.record_test("Thread Chat", category, passed, details, duration)
            
        except Exception as e:
            self.record_test("Thread Chat", category, False, str(e))
        
        # 3. 获取线程状态
        start_time = time.time()
        try:
            response = await self.client.get(f"{API_V1_PREFIX}/threads/{self.test_thread_id}")
            duration = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                passed = "current_stage" in data and "progress_percentage" in data
                details = f"Stage: {data.get('current_stage')}, Progress: {data.get('progress_percentage')}%"
                
                info(f"线程状态: {data.get('current_stage')}")
                info(f"进度: {data.get('progress_percentage')}%")
                
                if data.get("is_interrupted"):
                    warning(f"线程被中断: {data.get('interrupt_reason')}")
                
            else:
                passed = False
                details = f"Status: {response.status_code}, Response: {response.text}"
            
            self.record_test("Get Thread Status", category, passed, details, duration)
            
        except Exception as e:
            self.record_test("Get Thread Status", category, False, str(e))
        
        # 4. 列出线程
        start_time = time.time()
        try:
            response = await self.client.get(f"{API_V1_PREFIX}/threads?user_id=test_user_threads")
            duration = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                passed = "threads" in data
                thread_count = len(data.get("threads", []))
                details = f"Found {thread_count} threads"
                info(f"用户有 {thread_count} 个线程")
            else:
                passed = False
                details = f"Status: {response.status_code}, Response: {response.text}"
            
            self.record_test("List Threads", category, passed, details, duration)
            
        except Exception as e:
            self.record_test("List Threads", category, False, str(e))

    async def test_workflow_system(self):
        """测试工作流系统"""
        category = "workflow"
        info("⚙️ 开始测试工作流系统...")
        
        # 1. 获取工作流列表
        start_time = time.time()
        try:
            response = await self.client.get(f"{API_V1_PREFIX}/workflow/list")
            duration = (time.time() - start_time) * 1000
            
            # 这个端点可能返回404如果没有工作流数据
            passed = response.status_code in [200, 404]
            if response.status_code == 200:
                data = response.json()
                workflow_count = len(data.get("workflows", []))
                details = f"Found {workflow_count} workflows"
                info(f"发现 {workflow_count} 个工作流")
            else:
                details = f"Status: {response.status_code} (expected)"
            
            self.record_test("List Workflows", category, passed, details, duration)
            
        except Exception as e:
            self.record_test("List Workflows", category, False, str(e))
        
        # 2. 创建工作流（使用文本输入）
        start_time = time.time()
        try:
            workflow_data = {
                "resume_text": """
John Smith
Senior Software Engineer

Experience:
- Lead Developer at TechCorp (2020-2024)
  - Led team of 5 developers
  - Implemented microservices architecture
  - Reduced system latency by 40%

- Software Engineer at StartupXYZ (2018-2020)  
  - Developed REST APIs using Python/Django
  - Built responsive web applications
  - Collaborated with cross-functional teams

Education:
- MS Computer Science, Stanford University (2016-2018)
- BS Computer Science, UC Berkeley (2012-2016)

Skills:
- Languages: Python, JavaScript, Go, Java
- Frameworks: Django, React, FastAPI
- Databases: PostgreSQL, Redis, MongoDB
- Cloud: AWS, Docker, Kubernetes
""".strip(),
                "job_text": """
We are seeking a Senior Software Engineer to join our innovative team.

Requirements:
- 5+ years of software development experience
- Strong background in Python and web frameworks
- Experience with cloud technologies (AWS/GCP)
- Leadership experience preferred
- Excellent problem-solving skills

Responsibilities:
- Design and implement scalable systems
- Mentor junior developers
- Collaborate with product and design teams
- Drive technical decisions and architecture

Nice to have:
- Experience with microservices
- Kubernetes experience
- Machine learning background
""".strip(),
                "user_preferences": {
                    "style": "impact",
                    "quantify": True,
                    "ats_optimization": True
                },
                "auto_apply_patches": False
            }
            
            response = await self.client.post(f"{API_V1_PREFIX}/workflow/start", json=workflow_data)
            duration = (time.time() - start_time) * 1000
            
            if response.status_code in [200, 201]:
                data = response.json()
                self.test_workflow_id = data.get("workflow_id")
                passed = bool(self.test_workflow_id)
                details = f"Workflow ID: {self.test_workflow_id}"
                
                if passed:
                    info(f"创建工作流成功: {self.test_workflow_id}")
                    
            else:
                passed = False
                details = f"Status: {response.status_code}, Response: {response.text}"
            
            self.record_test("Create Workflow", category, passed, details, duration)
            
        except Exception as e:
            self.record_test("Create Workflow", category, False, str(e))
        
        # 3. 检查工作流状态（如果创建成功）
        if self.test_workflow_id:
            # 等待工作流开始处理
            await asyncio.sleep(3)
            
            start_time = time.time()
            try:
                response = await self.client.get(f"{API_V1_PREFIX}/workflow/{self.test_workflow_id}/status")
                duration = (time.time() - start_time) * 1000
                
                if response.status_code == 200:
                    data = response.json()
                    passed = "status" in data
                    details = f"Status: {data.get('status')}, Progress: {data.get('progress_percentage', 0)}%"
                    
                    info(f"工作流状态: {data.get('status')}")
                    info(f"当前代理: {data.get('current_agent', 'N/A')}")
                    
                else:
                    passed = False
                    details = f"Status: {response.status_code}, Response: {response.text}"
                
                self.record_test("Get Workflow Status", category, passed, details, duration)
                
            except Exception as e:
                self.record_test("Get Workflow Status", category, False, str(e))

    async def test_error_scenarios(self):
        """测试错误场景和边界条件"""
        category = "error_handling"
        info("🚨 开始测试错误场景...")
        
        # 1. 测试不存在的端点
        start_time = time.time()
        try:
            response = await self.client.get("/api/v1/nonexistent")
            duration = (time.time() - start_time) * 1000
            passed = response.status_code == 404
            details = f"Status: {response.status_code} (expected 404)"
            self.record_test("Nonexistent Endpoint", category, passed, details, duration)
        except Exception as e:
            self.record_test("Nonexistent Endpoint", category, False, str(e))
        
        # 2. 测试无效的线程ID
        start_time = time.time()
        try:
            response = await self.client.get(f"{API_V1_PREFIX}/threads/invalid_thread_id")
            duration = (time.time() - start_time) * 1000
            passed = response.status_code in [404, 400]
            details = f"Status: {response.status_code} (expected 4xx)"
            self.record_test("Invalid Thread ID", category, passed, details, duration)
        except Exception as e:
            self.record_test("Invalid Thread ID", category, False, str(e))
        
        # 3. 测试无效的JSON数据
        start_time = time.time()
        try:
            invalid_json = '{"invalid": json data}'
            response = await self.client.post(
                f"{API_V1_PREFIX}/threads",
                content=invalid_json,
                headers={"Content-Type": "application/json"}
            )
            duration = (time.time() - start_time) * 1000
            passed = response.status_code in [400, 422]
            details = f"Status: {response.status_code} (expected 4xx)"
            self.record_test("Invalid JSON Data", category, passed, details, duration)
        except Exception as e:
            self.record_test("Invalid JSON Data", category, False, str(e))
        
        # 4. 测试缺少必需字段
        start_time = time.time()
        try:
            incomplete_data = {"user_id": ""}  # 空的用户ID
            response = await self.client.post(f"{API_V1_PREFIX}/threads", json=incomplete_data)
            duration = (time.time() - start_time) * 1000
            passed = response.status_code in [400, 422]
            details = f"Status: {response.status_code} (expected 4xx)"
            self.record_test("Missing Required Fields", category, passed, details, duration)
        except Exception as e:
            self.record_test("Missing Required Fields", category, False, str(e))
        
        # 5. 测试过大的文件上传
        if self.test_conversation_id:
            start_time = time.time()
            try:
                # 创建一个大文件 (超过10MB限制)
                large_content = "A" * (11 * 1024 * 1024)  # 11MB
                files = {"file": ("large_file.txt", large_content.encode(), "text/plain")}
                data = {"message": "这是一个大文件"}
                
                response = await self.client.post(
                    f"{API_V1_PREFIX}/conversation/{self.test_conversation_id}/upload",
                    files=files,
                    data=data
                )
                duration = (time.time() - start_time) * 1000
                passed = response.status_code == 413  # Request Entity Too Large
                details = f"Status: {response.status_code} (expected 413)"
                self.record_test("Large File Upload", category, passed, details, duration)
            except Exception as e:
                self.record_test("Large File Upload", category, False, str(e))

    async def test_performance(self):
        """测试API性能"""
        category = "performance"
        info("🚀 开始性能测试...")
        
        # 记录性能数据
        performance_data = {}
        
        # 1. 健康检查响应时间
        response_times = []
        for i in range(5):
            start_time = time.time()
            try:
                response = await self.client.get("/health")
                duration = (time.time() - start_time) * 1000
                if response.status_code == 200:
                    response_times.append(duration)
            except Exception:
                pass
        
        if response_times:
            avg_response_time = sum(response_times) / len(response_times)
            max_response_time = max(response_times)
            min_response_time = min(response_times)
            
            performance_data["health_check"] = {
                "avg_ms": round(avg_response_time, 2),
                "max_ms": round(max_response_time, 2),
                "min_ms": round(min_response_time, 2),
                "samples": len(response_times)
            }
            
            passed = avg_response_time < 1000  # 平均响应时间小于1秒
            details = f"Avg: {avg_response_time:.2f}ms, Max: {max_response_time:.2f}ms"
            self.record_test("Health Check Performance", category, passed, details)
            
            info(f"健康检查性能: 平均 {avg_response_time:.2f}ms")
        
        # 2. 并发请求测试
        start_time = time.time()
        try:
            concurrent_requests = 5
            tasks = []
            
            for i in range(concurrent_requests):
                task = self.client.get("/health")
                tasks.append(task)
            
            responses = await asyncio.gather(*tasks, return_exceptions=True)
            duration = (time.time() - start_time) * 1000
            
            success_count = sum(1 for r in responses if hasattr(r, 'status_code') and r.status_code == 200)
            passed = success_count == concurrent_requests
            
            performance_data["concurrent_requests"] = {
                "total_requests": concurrent_requests,
                "successful_requests": success_count,
                "total_time_ms": round(duration, 2),
                "avg_time_per_request_ms": round(duration / concurrent_requests, 2)
            }
            
            details = f"{success_count}/{concurrent_requests} successful in {duration:.2f}ms"
            self.record_test("Concurrent Requests", category, passed, details, duration)
            
        except Exception as e:
            self.record_test("Concurrent Requests", category, False, str(e))
        
        # 保存性能数据
        self.test_results["performance"] = performance_data

    async def run_comprehensive_test(self):
        """运行完整的系统测试"""
        print(f"{Colors.HEADER}{'='*80}")
        print(f"🚀 Resume AI 全面API测试开始")
        print(f"📅 测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"🌐 API 地址: {API_BASE_URL}")
        print(f"⏱️  超时设置: {TEST_TIMEOUT}秒")
        print(f"{'='*80}{Colors.ENDC}")
        
        total_start_time = time.time()
        
        # 1. 基础健康检查
        await self.test_basic_health_checks()
        
        # 2. 传统对话系统测试
        await self.test_conversation_system()
        
        # 3. v1.2线程系统测试
        await self.test_threads_system()
        
        # 4. 工作流系统测试
        await self.test_workflow_system()
        
        # 5. 错误场景测试
        await self.test_error_scenarios()
        
        # 6. 性能测试
        await self.test_performance()
        
        total_duration = time.time() - total_start_time
        self.test_results["total_duration_seconds"] = round(total_duration, 2)
        
        # 输出测试结果
        self.print_comprehensive_summary()

    def print_comprehensive_summary(self):
        """打印详细的测试摘要"""
        print(f"\n{Colors.HEADER}{'='*80}")
        print("📊 全面测试结果摘要")
        print(f"{'='*80}{Colors.ENDC}")
        
        total = self.test_results["total"]
        passed = self.test_results["passed"]
        failed = self.test_results["failed"]
        skipped = self.test_results["skipped"]
        success_rate = (passed / total * 100) if total > 0 else 0
        
        print(f"{Colors.BOLD}总体统计:{Colors.ENDC}")
        print(f"  总测试数: {total}")
        print(f"  {Colors.OKGREEN}通过: {passed}{Colors.ENDC}")
        print(f"  {Colors.FAIL}失败: {failed}{Colors.ENDC}")
        print(f"  {Colors.WARNING}跳过: {skipped}{Colors.ENDC}")
        print(f"  {Colors.OKCYAN}成功率: {success_rate:.1f}%{Colors.ENDC}")
        print(f"  总耗时: {self.test_results['total_duration_seconds']}秒")
        
        # 按类别统计
        print(f"\n{Colors.BOLD}分类统计:{Colors.ENDC}")
        for category, stats in self.test_results["categories"].items():
            cat_total = stats["passed"] + stats["failed"]
            cat_rate = (stats["passed"] / cat_total * 100) if cat_total > 0 else 0
            print(f"  {category}: {stats['passed']}/{cat_total} ({cat_rate:.1f}%)")
        
        # 性能数据
        if self.test_results["performance"]:
            print(f"\n{Colors.BOLD}性能数据:{Colors.ENDC}")
            perf = self.test_results["performance"]
            
            if "health_check" in perf:
                hc = perf["health_check"]
                print(f"  健康检查: 平均 {hc['avg_ms']}ms (范围: {hc['min_ms']}-{hc['max_ms']}ms)")
            
            if "concurrent_requests" in perf:
                cr = perf["concurrent_requests"]
                print(f"  并发请求: {cr['successful_requests']}/{cr['total_requests']} 成功")
        
        # 对话日志摘要
        if self.test_results["conversation_logs"]:
            print(f"\n{Colors.BOLD}对话测试日志:{Colors.ENDC}")
            for log in self.test_results["conversation_logs"]:
                print(f"  {log['action']}: {log.get('conversation_id', 'N/A')}")
        
        # 失败的测试
        if failed > 0:
            print(f"\n{Colors.FAIL}失败的测试:{Colors.ENDC}")
            for test in self.test_results["details"]:
                if not test["passed"] and test["passed"] is not None:
                    print(f"  ❌ [{test['category']}] {test['test']}: {test['details']}")
        
        # 系统状态评估
        print(f"\n{Colors.BOLD}系统状态评估:{Colors.ENDC}")
        if success_rate >= 90:
            success("🎉 系统运行状态优秀！所有主要功能正常")
        elif success_rate >= 70:
            success("✅ 系统运行状态良好，部分功能可能需要注意")
        elif success_rate >= 50:
            warning("⚠️  系统基本可用，但存在一些问题需要修复")
        else:
            error("🚨 系统存在较多问题，需要紧急检查和修复")
        
        print(f"\n{Colors.HEADER}{'='*80}{Colors.ENDC}")
        
        # 保存详细结果到文件
        self.save_comprehensive_results()

    def save_comprehensive_results(self):
        """保存测试结果到文件"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"comprehensive_test_results_{timestamp}.json"
        
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(self.test_results, f, indent=2, ensure_ascii=False)
        
        info(f"📄 详细测试结果已保存到: {filename}")
        
        # 生成简化的报告
        summary_filename = f"test_summary_{timestamp}.txt"
        with open(summary_filename, "w", encoding="utf-8") as f:
            f.write(f"Resume AI API 测试摘要\n")
            f.write(f"测试时间: {self.test_results['timestamp']}\n")
            f.write(f"总测试数: {self.test_results['total']}\n")
            f.write(f"通过: {self.test_results['passed']}\n")
            f.write(f"失败: {self.test_results['failed']}\n")
            f.write(f"跳过: {self.test_results['skipped']}\n")
            f.write(f"成功率: {(self.test_results['passed'] / self.test_results['total'] * 100):.1f}%\n")
            f.write(f"总耗时: {self.test_results['total_duration_seconds']}秒\n\n")
            
            f.write("分类统计:\n")
            for category, stats in self.test_results["categories"].items():
                cat_total = stats["passed"] + stats["failed"]
                cat_rate = (stats["passed"] / cat_total * 100) if cat_total > 0 else 0
                f.write(f"  {category}: {stats['passed']}/{cat_total} ({cat_rate:.1f}%)\n")
        
        info(f"📝 测试摘要已保存到: {summary_filename}")

async def main():
    """主函数"""
    print(f"{Colors.BOLD}Resume AI 全面API测试工具{Colors.ENDC}")
    print("正在检查系统连接...")
    
    # 检查API是否可访问
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{API_BASE_URL}/health", timeout=10)
            if response.status_code != 200:
                error(f"API 服务器无法访问: {API_BASE_URL}")
                error("请确保运行 'make dev' 启动服务")
                sys.exit(1)
    except Exception as e:
        error(f"无法连接到API服务器: {e}")
        error("请确保运行 'make dev' 启动服务")
        sys.exit(1)
    
    success("API 服务器连接成功!")
    
    # 运行全面测试
    async with ComprehensiveAPITester() as tester:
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
