#!/usr/bin/env python3
"""
Resume AI 全面API测试脚本 - Comprehensive API Testing Script

这个脚本执行以下任务：
1. 测试所有API端点的功能完整性
2. 诊断和分析失败端点的根本原因  
3. 验证 localhost:8000/docs 是否覆盖所有功能
4. 生成详细的问题修复建议
5. 提供端到端测试场景

作者：Claude Code Assistant
日期：2024-08-22
"""

import asyncio
import json
import time
import traceback
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
import sys
import os

# HTTP client libraries
try:
    import httpx
    import requests
except ImportError:
    print("❌ 缺少必要的库。请安装：pip install httpx requests")
    sys.exit(1)

# Color output support
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    PURPLE = '\033[95m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'
    BOLD = '\033[1m'
    END = '\033[0m'


class APITestResult:
    """API测试结果封装"""
    def __init__(self, endpoint: str, method: str, success: bool, 
                 status_code: int = 0, response_time: float = 0.0, 
                 error: str = "", response_data: Any = None):
        self.endpoint = endpoint
        self.method = method
        self.success = success
        self.status_code = status_code
        self.response_time = response_time
        self.error = error
        self.response_data = response_data
        self.timestamp = datetime.utcnow()


class ResumeAPITester:
    """Resume AI API全面测试器"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url.rstrip('/')
        self.session = httpx.Client(timeout=30.0)
        self.results: List[APITestResult] = []
        self.test_data = {}  # 存储测试过程中生成的ID
        
    def __enter__(self):
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.session.close()
    
    def log(self, message: str, color: str = Colors.WHITE):
        """彩色日志输出"""
        print(f"{color}{message}{Colors.END}")
    
    async def test_endpoint(self, method: str, endpoint: str, 
                           data: Optional[Dict] = None, 
                           files: Optional[Dict] = None,
                           params: Optional[Dict] = None,
                           headers: Optional[Dict] = None) -> APITestResult:
        """测试单个API端点"""
        url = f"{self.base_url}{endpoint}"
        start_time = time.time()
        
        try:
            # 准备请求参数
            req_kwargs = {}
            if data:
                if method.upper() == 'GET':
                    req_kwargs['params'] = data
                else:
                    req_kwargs['json'] = data
            if files:
                req_kwargs['files'] = files
            if params:
                req_kwargs['params'] = params
            if headers:
                req_kwargs['headers'] = headers
                
            # 发送请求
            response = self.session.request(method.upper(), url, **req_kwargs)
            response_time = (time.time() - start_time) * 1000  # ms
            
            # 解析响应
            try:
                response_data = response.json() if response.content else {}
            except:
                response_data = {"raw_content": response.text[:500]}
            
            # 判断成功条件
            success = 200 <= response.status_code < 300
            error_msg = ""
            
            if not success:
                error_msg = f"HTTP {response.status_code}"
                if isinstance(response_data, dict) and 'detail' in response_data:
                    error_msg += f": {response_data['detail']}"
                elif isinstance(response_data, dict) and 'error' in response_data:
                    error_msg += f": {response_data['error']}"
                    
            result = APITestResult(
                endpoint=endpoint,
                method=method.upper(),
                success=success,
                status_code=response.status_code,
                response_time=response_time,
                error=error_msg,
                response_data=response_data
            )
            
        except Exception as e:
            response_time = (time.time() - start_time) * 1000
            result = APITestResult(
                endpoint=endpoint,
                method=method.upper(),
                success=False,
                status_code=0,
                response_time=response_time,
                error=f"Connection Error: {str(e)}"
            )
        
        self.results.append(result)
        return result
    
    async def test_openapi_docs(self) -> Dict[str, Any]:
        """测试OpenAPI文档覆盖度"""
        self.log(f"\n{Colors.CYAN}🔍 分析OpenAPI文档覆盖度...{Colors.END}")
        
        try:
            # 获取OpenAPI规范
            response = self.session.get(f"{self.base_url}/openapi.json")
            if response.status_code != 200:
                return {"error": "无法获取OpenAPI文档"}
                
            openapi_spec = response.json()
            paths = openapi_spec.get('paths', {})
            
            # 分析端点覆盖度
            documented_endpoints = []
            for path, methods in paths.items():
                for method in methods.keys():
                    if method not in ['parameters', 'description']:
                        documented_endpoints.append(f"{method.upper()} {path}")
            
            # 分析实际测试的端点
            tested_endpoints = [f"{r.method} {r.endpoint}" for r in self.results]
            
            # 计算覆盖度
            total_documented = len(documented_endpoints)
            total_tested = len(set(tested_endpoints))
            
            coverage_analysis = {
                "total_documented_endpoints": total_documented,
                "total_tested_endpoints": total_tested,
                "documented_endpoints": sorted(documented_endpoints),
                "tested_endpoints": sorted(set(tested_endpoints)),
                "missing_from_tests": list(set(documented_endpoints) - set(tested_endpoints)),
                "extra_in_tests": list(set(tested_endpoints) - set(documented_endpoints)),
                "coverage_percentage": (total_tested / total_documented * 100) if total_documented > 0 else 0,
                "openapi_info": {
                    "title": openapi_spec.get('info', {}).get('title', 'Unknown'),
                    "version": openapi_spec.get('info', {}).get('version', 'Unknown'),
                    "description": openapi_spec.get('info', {}).get('description', '')[:200] + '...'
                }
            }
            
            return coverage_analysis
            
        except Exception as e:
            return {"error": f"分析文档失败: {str(e)}"}
    
    async def diagnose_failure_root_causes(self) -> Dict[str, Any]:
        """深度诊断失败端点的根本原因"""
        self.log(f"\n{Colors.PURPLE}🔬 深度诊断失败端点...{Colors.END}")
        
        failed_results = [r for r in self.results if not r.success]
        if not failed_results:
            return {"message": "没有失败的端点需要诊断"}
        
        # 分类错误类型
        error_categories = {
            "database_errors": [],
            "dependency_errors": [],
            "not_found_errors": [],
            "validation_errors": [],
            "connection_errors": [],
            "server_errors": [],
            "other_errors": []
        }
        
        for result in failed_results:
            error_lower = result.error.lower()
            response_str = str(result.response_data).lower() if result.response_data else ""
            
            if "database" in error_lower or "db_session_error" in response_str:
                error_categories["database_errors"].append(result)
            elif "vector_service" in error_lower or "not defined" in error_lower:
                error_categories["dependency_errors"].append(result)
            elif result.status_code == 404 or "not found" in error_lower:
                error_categories["not_found_errors"].append(result)
            elif result.status_code in [400, 422]:
                error_categories["validation_errors"].append(result)
            elif "connection" in error_lower or result.status_code == 0:
                error_categories["connection_errors"].append(result)
            elif result.status_code >= 500:
                error_categories["server_errors"].append(result)
            else:
                error_categories["other_errors"].append(result)
        
        # 生成诊断报告
        diagnosis = {
            "total_failed_endpoints": len(failed_results),
            "error_distribution": {k: len(v) for k, v in error_categories.items() if v},
            "detailed_analysis": {},
            "recommended_fixes": []
        }
        
        # 详细分析每个错误类别
        for category, results in error_categories.items():
            if not results:
                continue
                
            diagnosis["detailed_analysis"][category] = {
                "count": len(results),
                "endpoints": [f"{r.method} {r.endpoint}" for r in results],
                "common_errors": list(set([r.error for r in results])),
                "sample_response": results[0].response_data if results else None
            }
        
        # 生成修复建议
        if error_categories["database_errors"]:
            diagnosis["recommended_fixes"].append({
                "priority": "高",
                "category": "数据库配置",
                "issue": "数据库连接或会话创建失败",
                "solution": "检查DATABASE_URL配置、确保PostgreSQL运行、初始化数据库表",
                "commands": [
                    "docker-compose ps  # 检查PostgreSQL状态",
                    "docker-compose logs postgres  # 查看数据库日志", 
                    "# 检查 .env 中的 DATABASE_URL 配置"
                ]
            })
            
        if error_categories["dependency_errors"]:
            diagnosis["recommended_fixes"].append({
                "priority": "高",
                "category": "依赖注入错误", 
                "issue": "vector_service等依赖未正确定义",
                "solution": "修复工作流路由中的依赖引用或实现缺失的服务",
                "commands": [
                    "# 在 workflow.py 中注释掉 vector_service 参数",
                    "# 或者实现 get_vector_store() 依赖函数"
                ]
            })
            
        if error_categories["not_found_errors"]:
            diagnosis["recommended_fixes"].append({
                "priority": "中",
                "category": "资源不存在",
                "issue": "尝试访问不存在的资源（线程、工作流等）",
                "solution": "需要先创建资源再访问，或改进错误处理",
                "commands": [
                    "# 先调用 POST /threads/ 创建线程",
                    "# 再调用其他线程相关端点"
                ]
            })
        
        return diagnosis
    
    async def run_comprehensive_tests(self):
        """执行全面的API测试"""
        self.log(f"{Colors.BOLD}🚀 Resume AI API 全面测试开始{Colors.END}")
        self.log(f"📍 测试地址: {self.base_url}")
        self.log(f"⏰ 测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # 1. 基础健康检查
        self.log(f"\n{Colors.GREEN}1️⃣ 基础健康检查{Colors.END}")
        await self.test_endpoint("GET", "/health")
        await self.test_endpoint("GET", "/docs")
        await self.test_endpoint("GET", "/redoc")
        await self.test_endpoint("GET", "/openapi.json")
        
        # 2. 文件上传功能测试
        self.log(f"\n{Colors.GREEN}2️⃣ 文件上传功能{Colors.END}")
        await self.test_endpoint("GET", "/api/v1/upload/supported-types")
        
        # 创建测试文件
        test_file_content = b"Test resume content for API testing"
        files = {"file": ("test_resume.txt", test_file_content, "text/plain")}
        
        # 测试文件上传端点
        upload_result = await self.test_endpoint("POST", "/api/v1/upload/resume", files=files)
        if upload_result.success and upload_result.response_data:
            file_id = upload_result.response_data.get("file_id")
            if file_id:
                self.test_data["uploaded_file_id"] = file_id
                await self.test_endpoint("DELETE", f"/api/v1/upload/{file_id}")
        
        await self.test_endpoint("POST", "/api/v1/upload/job-description", files=files)
        
        # 3. 线程管理功能测试
        self.log(f"\n{Colors.GREEN}3️⃣ 线程管理功能{Colors.END}")
        await self.test_endpoint("GET", "/api/v1/threads/health")
        await self.test_endpoint("GET", "/api/v1/threads")
        
        # 创建线程
        thread_data = {
            "user_id": "test_user_123",
            "initial_message": "请帮我优化简历",
            "job_description": "Senior Software Engineer position",
            "user_preferences": {"style": "professional"},
            "workflow_config": {"enable_human_review": True}
        }
        
        thread_result = await self.test_endpoint("POST", "/api/v1/threads", data=thread_data)
        thread_id = None
        if thread_result.success and thread_result.response_data:
            thread_id = thread_result.response_data.get("thread_id")
            if thread_id:
                self.test_data["created_thread_id"] = thread_id
        
        # 使用测试线程ID或默认ID进行线程操作测试
        test_thread_id = thread_id or "test_thread_123"
        
        # 测试线程操作
        await self.test_endpoint("GET", f"/api/v1/threads/{test_thread_id}")
        
        chat_data = {
            "message": "请分析我的简历并提供优化建议",
            "metadata": {"test": "api_testing"}
        }
        await self.test_endpoint("POST", f"/api/v1/threads/{test_thread_id}/chat", data=chat_data)
        
        confirm_data = {
            "action": "approve",
            "feedback": "看起来不错"
        }
        await self.test_endpoint("POST", f"/api/v1/threads/{test_thread_id}/confirm", data=confirm_data)
        
        await self.test_endpoint("POST", f"/api/v1/threads/{test_thread_id}/export")
        await self.test_endpoint("DELETE", f"/api/v1/threads/{test_thread_id}")
        
        # 4. 简历管理功能测试
        self.log(f"\n{Colors.GREEN}4️⃣ 简历管理功能{Colors.END}")
        await self.test_endpoint("GET", "/api/v1/resume")
        await self.test_endpoint("GET", "/api/v1/resume/test_resume_123")
        await self.test_endpoint("DELETE", "/api/v1/resume/test_resume_123")
        
        # 5. 工作流管理功能测试
        self.log(f"\n{Colors.GREEN}5️⃣ 工作流管理功能{Colors.END}")
        await self.test_endpoint("GET", "/api/v1/workflow/user/test_user_123")
        await self.test_endpoint("GET", "/api/v1/workflow/test_workflow_123")
        
        # 工作流文件上传测试
        workflow_files = {"file": ("workflow_resume.txt", test_file_content, "text/plain")}
        await self.test_endpoint("POST", "/api/v1/workflow/upload", files=workflow_files)
        
        # 工作流启动测试
        workflow_data = {
            "resume_text": "Software Engineer with 5 years experience",
            "job_text": "Looking for Senior Software Engineer",
            "user_preferences": {"focus": "technical_skills"},
            "auto_apply_patches": False
        }
        workflow_result = await self.test_endpoint("POST", "/api/v1/workflow/start", data=workflow_data)
        
        # 工作流控制测试
        test_workflow_id = "test_workflow_123"
        if workflow_result.success and workflow_result.response_data:
            test_workflow_id = workflow_result.response_data.get("workflow_id", test_workflow_id)
        
        await self.test_endpoint("POST", f"/api/v1/workflow/{test_workflow_id}/pause")
        await self.test_endpoint("POST", f"/api/v1/workflow/{test_workflow_id}/resume")
        await self.test_endpoint("POST", f"/api/v1/workflow/{test_workflow_id}/cancel")
        
        patch_data = {
            "patch_id": "test_patch_123",
            "approved": True,
            "user_comment": "Approved for testing"
        }
        await self.test_endpoint("POST", f"/api/v1/workflow/{test_workflow_id}/apply-patch", data=patch_data)
        
        self.log(f"\n{Colors.BOLD}✅ 所有测试完成！{Colors.END}")
    
    def generate_detailed_report(self, openapi_analysis: Dict, diagnosis: Dict) -> str:
        """生成详细的测试报告"""
        report = []
        
        # 报告头部
        report.append("# Resume AI API 全面测试报告")
        report.append(f"**测试时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"**测试地址**: {self.base_url}")
        report.append("")
        
        # 测试概览
        total_tests = len(self.results)
        successful_tests = len([r for r in self.results if r.success])
        failed_tests = total_tests - successful_tests
        success_rate = (successful_tests / total_tests * 100) if total_tests > 0 else 0
        
        report.append("## 📊 测试概览")
        report.append(f"- **总端点数**: {total_tests}")
        report.append(f"- **成功**: {successful_tests} ({success_rate:.1f}%)")
        report.append(f"- **失败**: {failed_tests} ({100-success_rate:.1f}%)")
        
        avg_response_time = sum(r.response_time for r in self.results) / len(self.results) if self.results else 0
        report.append(f"- **平均响应时间**: {avg_response_time:.2f}ms")
        report.append("")
        
        # API文档覆盖度分析
        if "error" not in openapi_analysis:
            report.append("## 📚 API文档覆盖度分析")
            report.append(f"- **文档中的端点总数**: {openapi_analysis['total_documented_endpoints']}")
            report.append(f"- **实际测试的端点数**: {openapi_analysis['total_tested_endpoints']}")
            report.append(f"- **覆盖率**: {openapi_analysis['coverage_percentage']:.1f}%")
            
            if openapi_analysis['missing_from_tests']:
                report.append("\n### 🔍 文档中但未测试的端点:")
                for endpoint in openapi_analysis['missing_from_tests']:
                    report.append(f"- `{endpoint}`")
            
            report.append("")
        
        # 成功的端点
        successful_results = [r for r in self.results if r.success]
        if successful_results:
            report.append("## ✅ 工作正常的端点")
            
            # 按功能模块分组
            modules = {}
            for result in successful_results:
                module = self._get_module_name(result.endpoint)
                if module not in modules:
                    modules[module] = []
                modules[module].append(result)
            
            for module, results in modules.items():
                report.append(f"\n### {module}")
                for result in results:
                    report.append(f"- **{result.method}** `{result.endpoint}` ✅")
                    report.append(f"  - 状态码: {result.status_code}")
                    report.append(f"  - 响应时间: {result.response_time:.2f}ms")
        
        # 失败的端点和根本原因分析
        if failed_tests > 0:
            report.append("\n## ❌ 需要修复的端点")
            
            if "error" not in diagnosis:
                report.append(f"\n### 🔬 根本原因分析")
                report.append(f"**失败端点总数**: {diagnosis['total_failed_endpoints']}")
                
                for category, analysis in diagnosis["detailed_analysis"].items():
                    if analysis["count"] > 0:
                        report.append(f"\n#### {category.replace('_', ' ').title()} ({analysis['count']}个)")
                        report.append("**端点列表**:")
                        for endpoint in analysis["endpoints"]:
                            report.append(f"- `{endpoint}`")
                        
                        report.append("\n**常见错误**:")
                        for error in analysis["common_errors"]:
                            report.append(f"- {error}")
        
        # 修复建议
        if "recommended_fixes" in diagnosis and diagnosis["recommended_fixes"]:
            report.append("\n## 🛠️ 修复建议")
            
            for i, fix in enumerate(diagnosis["recommended_fixes"], 1):
                report.append(f"\n### {i}. {fix['category']} (优先级: {fix['priority']})")
                report.append(f"**问题**: {fix['issue']}")
                report.append(f"**解决方案**: {fix['solution']}")
                
                if fix.get("commands"):
                    report.append("\n**执行命令**:")
                    report.append("```bash")
                    for cmd in fix["commands"]:
                        report.append(cmd)
                    report.append("```")
        
        # 性能分析
        report.append("\n## ⚡ 性能分析")
        if self.results:
            fastest = min(self.results, key=lambda x: x.response_time)
            slowest = max(self.results, key=lambda x: x.response_time)
            
            report.append(f"- **最快响应**: {fastest.response_time:.2f}ms ({fastest.method} {fastest.endpoint})")
            report.append(f"- **最慢响应**: {slowest.response_time:.2f}ms ({slowest.method} {slowest.endpoint})")
            report.append(f"- **平均响应时间**: {avg_response_time:.2f}ms")
        
        # 下一步建议
        report.append("\n## 🎯 下一步建议")
        
        if failed_tests == 0:
            report.append("🎉 所有端点都工作正常！建议：")
            report.append("1. 添加更多的集成测试场景")
            report.append("2. 实现端到端的用户流程测试")
            report.append("3. 添加性能基准测试")
        else:
            report.append("**立即修复**:")
            report.append("1. 修复数据库连接配置问题")
            report.append("2. 解决依赖注入错误（vector_service等）")
            report.append("3. 初始化必要的数据库表和服务")
            
            report.append("\n**功能完善**:")
            report.append("1. 实现完整的线程管理功能")
            report.append("2. 完善工作流执行逻辑")
            report.append("3. 添加适当的错误处理和用户反馈")
        
        # 测试数据
        report.append("\n## 📊 详细测试数据")
        report.append("```json")
        test_summary = {
            "test_statistics": {
                "total_tests": total_tests,
                "successful_tests": successful_tests,
                "failed_tests": failed_tests,
                "success_rate": success_rate,
                "average_response_time_ms": avg_response_time
            },
            "generated_test_data": self.test_data,
            "openapi_coverage": openapi_analysis if "error" not in openapi_analysis else None,
            "diagnosis_summary": diagnosis if "error" not in diagnosis else None
        }
        report.append(json.dumps(test_summary, indent=2, ensure_ascii=False))
        report.append("```")
        
        return "\n".join(report)
    
    def _get_module_name(self, endpoint: str) -> str:
        """根据端点路径确定功能模块名称"""
        if "/threads" in endpoint:
            return "线程管理 (Thread Management)"
        elif "/upload" in endpoint:
            return "文件上传 (File Upload)"
        elif "/workflow" in endpoint:
            return "工作流管理 (Workflow Management)"
        elif "/resume" in endpoint:
            return "简历管理 (Resume Management)"
        elif endpoint in ["/health", "/docs", "/redoc", "/openapi.json"]:
            return "基础服务 (Core Services)"
        else:
            return "其他功能 (Other Features)"
    
    def print_summary(self):
        """打印测试结果摘要"""
        total = len(self.results)
        successful = len([r for r in self.results if r.success])
        failed = total - successful
        
        self.log(f"\n{Colors.BOLD}📋 测试结果摘要{Colors.END}")
        self.log(f"{'='*50}")
        self.log(f"总测试数量: {Colors.CYAN}{total}{Colors.END}")
        self.log(f"成功: {Colors.GREEN}{successful}{Colors.END}")
        self.log(f"失败: {Colors.RED}{failed}{Colors.END}")
        self.log(f"成功率: {Colors.YELLOW}{(successful/total*100):.1f}%{Colors.END}")
        
        if failed > 0:
            self.log(f"\n{Colors.RED}❌ 失败的端点:{Colors.END}")
            for result in [r for r in self.results if not r.success]:
                self.log(f"  {result.method} {result.endpoint}: {result.error}")
        
        # 显示一些成功的关键端点
        key_successes = [r for r in self.results if r.success and r.endpoint in [
            "/health", "/api/v1/upload/supported-types", "/api/v1/threads"
        ]]
        
        if key_successes:
            self.log(f"\n{Colors.GREEN}✅ 关键端点工作正常:{Colors.END}")
            for result in key_successes:
                self.log(f"  {result.method} {result.endpoint} ({result.response_time:.1f}ms)")


async def main():
    """主测试函数"""
    print(f"{Colors.BOLD}🚀 Resume AI API 全面测试工具{Colors.END}")
    print("=" * 60)
    
    # 检查服务器是否可达
    try:
        response = requests.get("http://localhost:8000/health", timeout=5)
        if response.status_code != 200:
            print(f"{Colors.RED}❌ 服务器未正常运行。请先启动服务器：{Colors.END}")
            print("   docker-compose up -d  或  python start.py")
            return
    except requests.exceptions.RequestException:
        print(f"{Colors.RED}❌ 无法连接到服务器 http://localhost:8000{Colors.END}")
        print("   请确保服务器正在运行！")
        return
    
    # 执行测试
    with ResumeAPITester() as tester:
        try:
            # 运行全面测试
            await tester.run_comprehensive_tests()
            
            # 分析OpenAPI文档覆盖度
            openapi_analysis = await tester.test_openapi_docs()
            
            # 诊断失败根本原因  
            diagnosis = await tester.diagnose_failure_root_causes()
            
            # 打印摘要
            tester.print_summary()
            
            # 生成详细报告
            report_content = tester.generate_detailed_report(openapi_analysis, diagnosis)
            
            # 保存报告
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            report_filename = f"API_COMPREHENSIVE_TEST_REPORT_{timestamp}.md"
            
            with open(report_filename, 'w', encoding='utf-8') as f:
                f.write(report_content)
            
            print(f"\n{Colors.GREEN}📄 详细报告已保存: {report_filename}{Colors.END}")
            
            # 也保存JSON格式的原始数据
            json_filename = f"api_test_raw_data_{timestamp}.json"
            raw_data = {
                "test_results": [
                    {
                        "endpoint": r.endpoint,
                        "method": r.method,
                        "success": r.success,
                        "status_code": r.status_code,
                        "response_time_ms": r.response_time,
                        "error": r.error,
                        "timestamp": r.timestamp.isoformat()
                    } for r in tester.results
                ],
                "openapi_analysis": openapi_analysis,
                "diagnosis": diagnosis,
                "test_metadata": {
                    "base_url": tester.base_url,
                    "test_timestamp": datetime.now().isoformat(),
                    "generated_test_data": tester.test_data
                }
            }
            
            with open(json_filename, 'w', encoding='utf-8') as f:
                json.dump(raw_data, f, indent=2, ensure_ascii=False, default=str)
            
            print(f"{Colors.BLUE}📊 原始数据已保存: {json_filename}{Colors.END}")
            
            # 快速修复建议
            failed_count = len([r for r in tester.results if not r.success])
            if failed_count > 0:
                print(f"\n{Colors.YELLOW}🔧 快速修复建议:{Colors.END}")
                print("1. 检查数据库配置: docker-compose logs postgres")
                print("2. 修复工作流依赖: 编辑 workflow.py 移除 vector_service")
                print("3. 查看详细报告获取完整修复步骤")
            else:
                print(f"\n{Colors.GREEN}🎉 所有端点测试通过！API功能完整。{Colors.END}")
                
        except KeyboardInterrupt:
            print(f"\n{Colors.YELLOW}⏸️  测试被用户中断{Colors.END}")
        except Exception as e:
            print(f"\n{Colors.RED}❌ 测试执行失败: {str(e)}{Colors.END}")
            print("请检查错误信息并重试")
            traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())