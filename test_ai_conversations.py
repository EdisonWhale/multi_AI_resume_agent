#!/usr/bin/env python3
"""
Resume AI 多轮对话和AI功能全面测试

这个脚本专门测试：
1. 多轮对话功能
2. AI回复能力
3. 文件上传和处理
4. 线程管理和状态跟踪
5. 工作流执行
6. 端到端AI交互

作者：Claude Code Assistant
日期：2024-08-22
"""

import asyncio
import json
import time
import httpx
from datetime import datetime
from typing import Dict, List, Any
import os
import tempfile

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    PURPLE = '\033[95m'
    CYAN = '\033[96m'
    BOLD = '\033[1m'
    END = '\033[0m'


class AIConversationTester:
    """AI对话和交互测试器"""
    
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=60.0)
        self.test_results = []
        self.created_resources = []  # 追踪创建的资源以便清理
        
    async def __aenter__(self):
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()
        
    def log(self, message: str, color: str = Colors.BLUE):
        print(f"{color}{message}{Colors.END}")
        
    def success(self, message: str):
        self.log(f"✅ {message}", Colors.GREEN)
        
    def error(self, message: str):
        self.log(f"❌ {message}", Colors.RED)
        
    def info(self, message: str):
        self.log(f"ℹ️  {message}", Colors.CYAN)
        
    async def test_basic_health_check(self) -> bool:
        """测试基础健康检查"""
        self.log(f"\n{Colors.PURPLE}🏥 基础健康检查{Colors.END}")
        
        try:
            response = await self.client.get(f"{self.base_url}/health")
            if response.status_code == 200:
                data = response.json()
                self.success(f"服务器健康 - 版本: {data.get('version', 'unknown')}")
                return True
            else:
                self.error(f"健康检查失败: HTTP {response.status_code}")
                return False
        except Exception as e:
            self.error(f"健康检查异常: {e}")
            return False
    
    async def test_api_docs_availability(self) -> bool:
        """测试API文档可用性"""
        self.log(f"\n{Colors.PURPLE}📚 API文档可用性测试{Colors.END}")
        
        endpoints = [
            ("/docs", "Swagger UI"),
            ("/redoc", "ReDoc"),
            ("/openapi.json", "OpenAPI规范")
        ]
        
        all_available = True
        for endpoint, name in endpoints:
            try:
                response = await self.client.get(f"{self.base_url}{endpoint}")
                if response.status_code == 200:
                    self.success(f"{name} 可用")
                else:
                    self.error(f"{name} 不可用: HTTP {response.status_code}")
                    all_available = False
            except Exception as e:
                self.error(f"{name} 异常: {e}")
                all_available = False
                
        return all_available
    
    async def test_file_upload_functionality(self) -> str:
        """测试文件上传功能"""
        self.log(f"\n{Colors.PURPLE}📁 文件上传功能测试{Colors.END}")
        
        try:
            # 1. 获取支持的文件类型
            response = await self.client.get(f"{self.base_url}/api/v1/upload/supported-types")
            if response.status_code == 200:
                types_data = response.json()
                self.success(f"支持的文件类型: {types_data['supported_types']}")
            else:
                self.error("无法获取支持的文件类型")
                
            # 2. 创建测试简历文件
            test_resume_content = """
John Doe
Software Engineer

EXPERIENCE
Senior Software Engineer | ABC Tech | 2020-2023
• Led a team of 5 engineers developing microservices architecture
• Increased system performance by 40% through optimization
• Implemented automated testing reducing bugs by 60%

Software Engineer | XYZ Corp | 2018-2020  
• Developed web applications using React and Node.js
• Collaborated with product team on feature requirements
• Maintained 99.9% system uptime

SKILLS
• Programming: Python, JavaScript, Go, Java
• Frameworks: React, Node.js, Django, FastAPI
• Databases: PostgreSQL, MongoDB, Redis
• Cloud: AWS, Docker, Kubernetes

EDUCATION
Bachelor of Computer Science | University of Technology | 2018
            """.strip()
            
            # 3. 上传简历文件
            files = {
                "file": ("john_doe_resume.txt", test_resume_content, "text/plain")
            }
            data = {"auto_process": "true"}
            
            response = await self.client.post(
                f"{self.base_url}/api/v1/upload/resume",
                files=files,
                data=data
            )
            
            if response.status_code == 200:
                upload_data = response.json()
                file_id = upload_data.get("file_id")
                self.success(f"简历上传成功: {file_id}")
                self.created_resources.append(("file", file_id))
                return file_id
            else:
                self.error(f"简历上传失败: HTTP {response.status_code}, {response.text}")
                return ""
                
        except Exception as e:
            self.error(f"文件上传测试异常: {e}")
            return ""
    
    async def test_thread_creation_and_management(self) -> str:
        """测试线程创建和管理"""
        self.log(f"\n{Colors.PURPLE}🧵 线程管理功能测试{Colors.END}")
        
        try:
            # 1. 创建新线程
            thread_data = {
                "user_id": "test_user_ai_conversation",
                "initial_message": "你好！我需要优化我的简历，请帮助我。",
                "job_description": "我正在申请Senior Software Engineer职位，要求有Python、FastAPI和云服务经验。",
                "user_preferences": {
                    "style": "professional",
                    "focus": "technical_skills"
                },
                "workflow_config": {
                    "enable_human_review": True
                }
            }
            
            response = await self.client.post(
                f"{self.base_url}/api/v1/threads",
                json=thread_data
            )
            
            if response.status_code == 201:
                thread_response = response.json()
                thread_id = thread_response.get("thread_id")
                self.success(f"线程创建成功: {thread_id}")
                self.created_resources.append(("thread", thread_id))
                return thread_id
            else:
                self.error(f"线程创建失败: HTTP {response.status_code}, {response.text}")
                return ""
                
        except Exception as e:
            self.error(f"线程创建异常: {e}")
            return ""
    
    async def test_multi_turn_conversation(self, thread_id: str) -> bool:
        """测试多轮对话功能"""
        if not thread_id:
            return False
            
        self.log(f"\n{Colors.PURPLE}💬 多轮对话功能测试{Colors.END}")
        
        # 定义对话序列
        conversation_turns = [
            {
                "message": "请分析我刚才上传的简历有什么优点和不足",
                "expected_keywords": ["简历", "分析", "优点", "不足"]
            },
            {
                "message": "请帮我重写工作经验部分，让它更有量化指标",
                "expected_keywords": ["重写", "工作经验", "量化", "指标"]
            },
            {
                "message": "针对Senior Software Engineer职位，我还需要加什么技能？",
                "expected_keywords": ["技能", "Senior", "Engineer", "职位"]
            },
            {
                "message": "请生成最终优化版本的简历",
                "expected_keywords": ["生成", "优化", "简历", "版本"]
            }
        ]
        
        all_successful = True
        conversation_history = []
        
        for i, turn in enumerate(conversation_turns, 1):
            self.info(f"对话轮次 {i}: {turn['message'][:50]}...")
            
            try:
                # 发送消息
                chat_data = {
                    "message": turn["message"],
                    "metadata": {
                        "turn_number": i,
                        "test": "multi_turn_conversation"
                    }
                }
                
                response = await self.client.post(
                    f"{self.base_url}/api/v1/threads/{thread_id}/chat",
                    json=chat_data
                )
                
                if response.status_code == 200:
                    chat_response = response.json()
                    messages = chat_response.get("messages", [])
                    current_stage = chat_response.get("current_stage", "unknown")
                    progress = chat_response.get("progress_percentage", 0)
                    
                    self.success(f"轮次 {i} 成功 - 阶段: {current_stage}, 进度: {progress}%")
                    
                    # 记录对话历史
                    conversation_history.append({
                        "turn": i,
                        "user_message": turn["message"],
                        "ai_messages": messages,
                        "stage": current_stage,
                        "progress": progress
                    })
                    
                    # 检查AI回复内容（如果有）
                    if messages:
                        for msg in messages:
                            if msg.get("role") == "assistant":
                                content = msg.get("content", "")
                                self.info(f"AI回复预览: {content[:100]}...")
                                
                                # 简单的关键词检查（表明AI正在理解和回应）
                                relevant_found = any(
                                    keyword.lower() in content.lower() 
                                    for keyword in turn.get("expected_keywords", [])
                                )
                                if relevant_found:
                                    self.success(f"AI回复包含相关内容")
                                else:
                                    self.info("AI回复可能需要更多上下文")
                else:
                    self.error(f"轮次 {i} 失败: HTTP {response.status_code}, {response.text}")
                    all_successful = False
                    
                # 等待一下避免请求过快
                await asyncio.sleep(2)
                
            except Exception as e:
                self.error(f"轮次 {i} 异常: {e}")
                all_successful = False
        
        # 保存对话历史
        history_file = f"conversation_history_{thread_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        try:
            with open(history_file, 'w', encoding='utf-8') as f:
                json.dump({
                    "thread_id": thread_id,
                    "test_time": datetime.now().isoformat(),
                    "conversation_history": conversation_history,
                    "success": all_successful
                }, f, indent=2, ensure_ascii=False)
            self.info(f"对话历史已保存: {history_file}")
        except Exception as e:
            self.error(f"无法保存对话历史: {e}")
        
        return all_successful
    
    async def test_thread_status_tracking(self, thread_id: str) -> bool:
        """测试线程状态跟踪"""
        if not thread_id:
            return False
            
        self.log(f"\n{Colors.PURPLE}📊 线程状态跟踪测试{Colors.END}")
        
        try:
            response = await self.client.get(f"{self.base_url}/api/v1/threads/{thread_id}")
            
            if response.status_code == 200:
                status_data = response.json()
                
                self.success("线程状态获取成功")
                self.info(f"当前阶段: {status_data.get('current_stage', 'unknown')}")
                self.info(f"进度: {status_data.get('progress_percentage', 0)}%")
                self.info(f"消息数量: {status_data.get('message_count', 0)}")
                self.info(f"等待用户: {status_data.get('waiting_for_user', False)}")
                
                return True
            else:
                self.error(f"状态获取失败: HTTP {response.status_code}")
                return False
                
        except Exception as e:
            self.error(f"状态跟踪异常: {e}")
            return False
    
    async def test_workflow_functionality(self) -> bool:
        """测试工作流功能"""
        self.log(f"\n{Colors.PURPLE}⚙️ 工作流功能测试{Colors.END}")
        
        try:
            # 1. 测试工作流启动
            workflow_data = {
                "resume_text": "Python Developer with 3 years experience in web development.",
                "job_text": "Looking for Senior Python Developer with FastAPI experience.",
                "user_preferences": {"focus": "backend_skills"},
                "auto_apply_patches": False
            }
            
            response = await self.client.post(
                f"{self.base_url}/api/v1/workflow/start",
                json=workflow_data
            )
            
            if response.status_code == 200:
                workflow_response = response.json()
                workflow_id = workflow_response.get("workflow_id")
                self.success(f"工作流启动成功: {workflow_id}")
                self.created_resources.append(("workflow", workflow_id))
                
                # 2. 测试工作流状态查询
                await asyncio.sleep(3)  # 给工作流一些执行时间
                
                status_response = await self.client.get(f"{self.base_url}/api/v1/workflow/{workflow_id}")
                if status_response.status_code == 200:
                    status_data = status_response.json()
                    self.success("工作流状态查询成功")
                    self.info(f"状态: {status_data.get('status', 'unknown')}")
                    self.info(f"进度: {status_data.get('progress_percentage', 0)}%")
                else:
                    self.error(f"工作流状态查询失败: HTTP {status_response.status_code}")
                
                return True
            else:
                self.error(f"工作流启动失败: HTTP {response.status_code}, {response.text}")
                return False
                
        except Exception as e:
            self.error(f"工作流测试异常: {e}")
            return False
    
    async def test_ai_response_quality(self, thread_id: str) -> Dict[str, Any]:
        """测试AI回复质量"""
        if not thread_id:
            return {"quality_score": 0, "details": "No thread available"}
            
        self.log(f"\n{Colors.PURPLE}🤖 AI回复质量测试{Colors.END}")
        
        quality_tests = [
            {
                "test_name": "简历分析能力",
                "message": "请详细分析这份简历的优势和改进建议",
                "quality_indicators": ["优势", "建议", "改进", "分析", "技能", "经验"]
            },
            {
                "test_name": "专业建议能力", 
                "message": "作为HR专家，你认为这份简历最需要改进的3个地方是什么？",
                "quality_indicators": ["HR", "改进", "建议", "专业", "突出", "优化"]
            },
            {
                "test_name": "技术理解能力",
                "message": "针对FastAPI和微服务架构，我应该如何在简历中体现相关经验？",
                "quality_indicators": ["FastAPI", "微服务", "架构", "经验", "技术", "项目"]
            }
        ]
        
        quality_scores = []
        detailed_results = []
        
        for test in quality_tests:
            try:
                chat_data = {
                    "message": test["message"],
                    "metadata": {"test": "quality_assessment", "test_name": test["test_name"]}
                }
                
                response = await self.client.post(
                    f"{self.base_url}/api/v1/threads/{thread_id}/chat",
                    json=chat_data
                )
                
                if response.status_code == 200:
                    chat_response = response.json()
                    messages = chat_response.get("messages", [])
                    
                    # 分析AI回复质量
                    score = 0
                    content_length = 0
                    indicator_matches = 0
                    
                    for msg in messages:
                        if msg.get("role") == "assistant":
                            content = msg.get("content", "")
                            content_length += len(content)
                            
                            # 检查质量指标
                            for indicator in test["quality_indicators"]:
                                if indicator.lower() in content.lower():
                                    indicator_matches += 1
                    
                    # 计算质量分数
                    if content_length > 50:  # 至少有一定长度的回复
                        score += 30
                    if content_length > 200:  # 详细回复
                        score += 20
                    if indicator_matches >= len(test["quality_indicators"]) // 2:  # 包含一半以上的关键指标
                        score += 30
                    if indicator_matches >= len(test["quality_indicators"]) * 0.8:  # 包含大部分关键指标
                        score += 20
                    
                    quality_scores.append(score)
                    detailed_results.append({
                        "test_name": test["test_name"],
                        "score": score,
                        "content_length": content_length,
                        "indicator_matches": indicator_matches,
                        "total_indicators": len(test["quality_indicators"])
                    })
                    
                    self.info(f"{test['test_name']} - 质量分数: {score}/100")
                    
                else:
                    self.error(f"{test['test_name']} - 请求失败")
                    quality_scores.append(0)
                    
                await asyncio.sleep(2)
                
            except Exception as e:
                self.error(f"{test['test_name']} - 异常: {e}")
                quality_scores.append(0)
        
        overall_score = sum(quality_scores) / len(quality_scores) if quality_scores else 0
        
        quality_result = {
            "overall_quality_score": overall_score,
            "individual_scores": quality_scores,
            "detailed_results": detailed_results,
            "assessment": "excellent" if overall_score >= 80 else
                        "good" if overall_score >= 60 else  
                        "fair" if overall_score >= 40 else "poor"
        }
        
        self.info(f"整体AI质量分数: {overall_score:.1f}/100 ({quality_result['assessment']})")
        
        return quality_result
    
    async def cleanup_resources(self):
        """清理测试创建的资源"""
        self.log(f"\n{Colors.PURPLE}🧹 清理测试资源{Colors.END}")
        
        for resource_type, resource_id in self.created_resources:
            try:
                if resource_type == "thread":
                    response = await self.client.delete(f"{self.base_url}/api/v1/threads/{resource_id}")
                    if response.status_code in [200, 204]:
                        self.success(f"线程清理成功: {resource_id}")
                    else:
                        self.info(f"线程清理跳过: {resource_id} (可能已经清理)")
                        
                elif resource_type == "file":
                    response = await self.client.delete(f"{self.base_url}/api/v1/upload/{resource_id}")
                    if response.status_code in [200, 204]:
                        self.success(f"文件清理成功: {resource_id}")
                    else:
                        self.info(f"文件清理跳过: {resource_id}")
                        
            except Exception as e:
                self.info(f"资源清理异常 ({resource_type} {resource_id}): {e}")
    
    async def run_comprehensive_ai_test(self):
        """运行全面的AI交互测试"""
        self.log(f"{Colors.BOLD}🤖 Resume AI 全面AI交互测试开始{Colors.END}")
        self.log("="*60)
        
        test_results = {
            "start_time": datetime.now().isoformat(),
            "tests": {}
        }
        
        try:
            # 1. 基础健康检查
            health_ok = await self.test_basic_health_check()
            test_results["tests"]["health_check"] = health_ok
            
            if not health_ok:
                self.error("基础服务不可用，中断测试")
                return test_results
            
            # 2. API文档检查
            docs_ok = await self.test_api_docs_availability()
            test_results["tests"]["api_docs"] = docs_ok
            
            # 3. 文件上传测试
            file_id = await self.test_file_upload_functionality()
            test_results["tests"]["file_upload"] = bool(file_id)
            
            # 4. 线程创建测试
            thread_id = await self.test_thread_creation_and_management()
            test_results["tests"]["thread_creation"] = bool(thread_id)
            
            if thread_id:
                # 5. 多轮对话测试
                conversation_ok = await self.test_multi_turn_conversation(thread_id)
                test_results["tests"]["multi_turn_conversation"] = conversation_ok
                
                # 6. 线程状态测试
                status_ok = await self.test_thread_status_tracking(thread_id)
                test_results["tests"]["thread_status"] = status_ok
                
                # 7. AI回复质量测试
                quality_result = await self.test_ai_response_quality(thread_id)
                test_results["tests"]["ai_quality"] = quality_result
            
            # 8. 工作流测试
            workflow_ok = await self.test_workflow_functionality()
            test_results["tests"]["workflow"] = workflow_ok
            
        except Exception as e:
            self.error(f"测试执行异常: {e}")
            test_results["error"] = str(e)
        
        finally:
            # 9. 资源清理
            await self.cleanup_resources()
            
            test_results["end_time"] = datetime.now().isoformat()
            
            # 生成测试报告
            await self.generate_test_report(test_results)
    
    async def generate_test_report(self, test_results: Dict[str, Any]):
        """生成测试报告"""
        self.log(f"\n{Colors.BOLD}📊 测试结果总结{Colors.END}")
        self.log("="*50)
        
        tests = test_results.get("tests", {})
        
        # 统计成功率
        total_tests = len(tests)
        successful_tests = sum(1 for result in tests.values() if 
                             (isinstance(result, bool) and result) or
                             (isinstance(result, dict) and result.get("overall_quality_score", 0) > 50))
        
        success_rate = (successful_tests / total_tests * 100) if total_tests > 0 else 0
        
        # 显示结果
        for test_name, result in tests.items():
            if isinstance(result, bool):
                status = "✅ 成功" if result else "❌ 失败"
                self.log(f"{test_name}: {status}")
            elif isinstance(result, dict) and "overall_quality_score" in result:
                score = result["overall_quality_score"]
                assessment = result["assessment"]
                status = "✅ 优秀" if score >= 80 else "⚠️ 良好" if score >= 60 else "❌ 需改进"
                self.log(f"{test_name}: {status} ({score:.1f}/100, {assessment})")
            else:
                self.log(f"{test_name}: ℹ️ 已执行")
        
        self.log(f"\n总体成功率: {success_rate:.1f}% ({successful_tests}/{total_tests})")
        
        # 保存详细报告
        report_file = f"AI_CONVERSATION_TEST_REPORT_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        try:
            with open(report_file, 'w', encoding='utf-8') as f:
                json.dump(test_results, f, indent=2, ensure_ascii=False)
            self.success(f"详细测试报告已保存: {report_file}")
        except Exception as e:
            self.error(f"无法保存测试报告: {e}")
        
        # 结论和建议
        self.log(f"\n{Colors.BOLD}🎯 测试结论{Colors.END}")
        
        if success_rate >= 80:
            self.success("Resume AI系统运行良好，AI交互功能基本完整！")
        elif success_rate >= 60:
            self.info("Resume AI系统基本可用，部分功能需要优化。")
        else:
            self.error("Resume AI系统存在较多问题，需要进一步修复。")
        
        # 具体建议
        if not tests.get("thread_creation", False):
            self.info("建议检查线程管理服务和数据库连接")
            
        if not tests.get("multi_turn_conversation", False):
            self.info("建议检查AI对话逻辑和状态管理")
            
        ai_quality = tests.get("ai_quality", {})
        if isinstance(ai_quality, dict) and ai_quality.get("overall_quality_score", 0) < 60:
            self.info("建议改进AI回复质量和上下文理解")


async def main():
    """主函数"""
    async with AIConversationTester() as tester:
        await tester.run_comprehensive_ai_test()


if __name__ == "__main__":
    asyncio.run(main())