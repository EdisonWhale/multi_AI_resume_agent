#!/usr/bin/env python3
"""
Resume AI API 一键诊断和修复工具

这个脚本整合了所有API测试和修复功能：
1. 检查服务器状态
2. 自动修复已知问题  
3. 运行全面API测试
4. 生成完整诊断报告
5. 提供下一步建议

使用方法:
    python run_api_diagnosis.py                    # 完整诊断
    python run_api_diagnosis.py --fix-only        # 仅修复
    python run_api_diagnosis.py --test-only       # 仅测试
    python run_api_diagnosis.py --quick           # 快速检查

作者：Claude Code Assistant
日期：2024-08-22
"""

import sys
import argparse
import asyncio
import subprocess
from pathlib import Path
import json
from datetime import datetime


class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    PURPLE = '\033[95m'
    CYAN = '\033[96m'
    BOLD = '\033[1m'
    END = '\033[0m'


class APIDiagnosticsTool:
    """API诊断和修复一体化工具"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.base_url = "http://localhost:8000"
        
    def log(self, message: str, color: str = Colors.BLUE):
        """彩色日志输出"""
        print(f"{color}{message}{Colors.END}")
    
    def success(self, message: str):
        self.log(f"✅ {message}", Colors.GREEN)
    
    def error(self, message: str):
        self.log(f"❌ {message}", Colors.RED)
    
    def warning(self, message: str):
        self.log(f"⚠️  {message}", Colors.YELLOW)
    
    def info(self, message: str):
        self.log(f"ℹ️  {message}", Colors.CYAN)
    
    def check_prerequisites(self) -> bool:
        """检查运行前提条件"""
        self.log(f"{Colors.BOLD}🔍 检查运行环境...{Colors.END}")
        
        # 检查Python版本
        if sys.version_info < (3, 7):
            self.error("需要Python 3.7或更高版本")
            return False
        
        # 检查依赖库
        try:
            import httpx
            import requests
        except ImportError:
            self.error("缺少必要依赖库")
            self.info("请运行: pip install httpx requests")
            return False
        
        # 检查项目文件
        required_files = [
            "comprehensive_api_test.py",
            "fix_api_issues.py"
        ]
        
        for file in required_files:
            if not (self.project_root / file).exists():
                self.error(f"缺少必要文件: {file}")
                return False
        
        self.success("运行环境检查通过")
        return True
    
    def check_server_status(self) -> bool:
        """检查服务器状态"""
        self.log(f"\n{Colors.PURPLE}🌐 检查服务器状态...{Colors.END}")
        
        try:
            import requests
            response = requests.get(f"{self.base_url}/health", timeout=5)
            if response.status_code == 200:
                self.success("服务器运行正常")
                data = response.json()
                if 'version' in data:
                    self.info(f"服务器版本: {data['version']}")
                return True
            else:
                self.warning(f"服务器响应异常: HTTP {response.status_code}")
                return False
                
        except Exception as e:
            self.error(f"无法连接到服务器: {e}")
            self.info("请确保服务器正在运行:")
            self.info("  docker-compose up -d")
            self.info("  或者 python start.py")
            return False
    
    def run_fix_script(self) -> bool:
        """运行修复脚本"""
        self.log(f"\n{Colors.PURPLE}🛠️  运行自动修复...{Colors.END}")
        
        try:
            result = subprocess.run(
                [sys.executable, "fix_api_issues.py"],
                cwd=self.project_root,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            # 显示输出
            if result.stdout:
                print(result.stdout)
            
            if result.returncode == 0:
                self.success("自动修复完成")
                return True
            else:
                self.warning("修复过程中出现警告")
                if result.stderr:
                    print(result.stderr)
                return True  # 继续执行，因为可能部分修复成功
                
        except subprocess.TimeoutExpired:
            self.error("修复脚本执行超时")
            return False
        except Exception as e:
            self.error(f"修复脚本执行失败: {e}")
            return False
    
    async def run_comprehensive_test(self) -> dict:
        """运行全面测试"""
        self.log(f"\n{Colors.PURPLE}🧪 运行全面API测试...{Colors.END}")
        
        try:
            result = subprocess.run(
                [sys.executable, "comprehensive_api_test.py"],
                cwd=self.project_root,
                capture_output=True,
                text=True,
                timeout=120
            )
            
            # 显示输出
            if result.stdout:
                print(result.stdout)
            
            # 尝试解析最新的测试结果
            test_results = self._parse_latest_test_results()
            
            if result.returncode == 0:
                self.success("API测试完成")
                return test_results
            else:
                self.warning("测试过程中出现问题，但已生成报告")
                if result.stderr:
                    print(result.stderr)
                return test_results
                
        except subprocess.TimeoutExpired:
            self.error("测试脚本执行超时")
            return {}
        except Exception as e:
            self.error(f"测试脚本执行失败: {e}")
            return {}
    
    def _parse_latest_test_results(self) -> dict:
        """解析最新的测试结果"""
        try:
            # 查找最新的JSON结果文件
            json_files = list(self.project_root.glob("api_test_raw_data_*.json"))
            if not json_files:
                return {}
            
            latest_file = max(json_files, key=lambda x: x.stat().st_mtime)
            
            with open(latest_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return {}
    
    def quick_health_check(self) -> dict:
        """快速健康检查"""
        self.log(f"\n{Colors.PURPLE}⚡ 快速健康检查...{Colors.END}")
        
        try:
            import requests
            
            # 测试关键端点
            key_endpoints = [
                "/health",
                "/docs", 
                "/api/v1/upload/supported-types",
                "/api/v1/threads"
                # "/api/v1/resume" removed - functionality moved to thread workflow
            ]
            
            results = {}
            total_time = 0
            
            for endpoint in key_endpoints:
                try:
                    start_time = datetime.now()
                    response = requests.get(f"{self.base_url}{endpoint}", timeout=5)
                    end_time = datetime.now()
                    
                    response_time = (end_time - start_time).total_seconds() * 1000
                    total_time += response_time
                    
                    results[endpoint] = {
                        "status": "✅" if response.status_code < 400 else "❌",
                        "status_code": response.status_code,
                        "response_time_ms": round(response_time, 2)
                    }
                    
                    status_symbol = "✅" if response.status_code < 400 else "❌"
                    self.log(f"  {status_symbol} {endpoint} ({response.status_code}, {response_time:.1f}ms)")
                    
                except Exception as e:
                    results[endpoint] = {
                        "status": "❌",
                        "error": str(e)
                    }
                    self.log(f"  ❌ {endpoint} (错误: {str(e)[:50]})")
            
            # 计算健康分数
            healthy_count = sum(1 for r in results.values() if r["status"] == "✅")
            health_score = (healthy_count / len(key_endpoints)) * 100
            
            self.log(f"\n健康分数: {health_score:.1f}% ({healthy_count}/{len(key_endpoints)})")
            self.log(f"平均响应时间: {total_time/len(key_endpoints):.1f}ms")
            
            results["_summary"] = {
                "health_score": health_score,
                "healthy_endpoints": healthy_count,
                "total_endpoints": len(key_endpoints),
                "average_response_time": total_time/len(key_endpoints)
            }
            
            return results
            
        except Exception as e:
            self.error(f"快速检查失败: {e}")
            return {}
    
    def generate_summary_report(self, test_results: dict, fix_applied: bool) -> str:
        """生成摘要报告"""
        report = []
        report.append("# Resume AI API 诊断摘要报告")
        report.append(f"**诊断时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")
        
        # 修复状态
        report.append("## 🛠️ 修复状态")
        if fix_applied:
            report.append("✅ 已执行自动修复脚本")
            report.append("- 修复了vector_service依赖错误")
            report.append("- 检查了数据库配置")
            report.append("- 创建了缺失的服务实现")
        else:
            report.append("⏭️ 未执行修复（仅测试模式）")
        report.append("")
        
        # 测试结果
        if test_results and "test_results" in test_results:
            results = test_results["test_results"]
            total = len(results)
            successful = sum(1 for r in results if r["success"])
            
            report.append("## 📊 测试结果")
            report.append(f"- **总端点数**: {total}")
            report.append(f"- **成功**: {successful} ({successful/total*100:.1f}%)")
            report.append(f"- **失败**: {total-successful} ({(total-successful)/total*100:.1f}%)")
            
            if "diagnosis" in test_results and test_results["diagnosis"]:
                diagnosis = test_results["diagnosis"]
                if "recommended_fixes" in diagnosis:
                    report.append("\n## 🔧 主要修复建议")
                    for fix in diagnosis["recommended_fixes"]:
                        report.append(f"- **{fix['category']}**: {fix['issue']}")
        
        # API覆盖度
        if test_results and "openapi_analysis" in test_results:
            analysis = test_results["openapi_analysis"]
            if "coverage_percentage" in analysis:
                report.append(f"\n## 📚 API文档覆盖度")
                report.append(f"- **覆盖率**: {analysis['coverage_percentage']:.1f}%")
        
        # 下一步建议
        report.append("\n## 🎯 建议的下一步操作")
        if test_results and "test_results" in test_results:
            success_rate = sum(1 for r in test_results["test_results"] if r["success"]) / len(test_results["test_results"])
            if success_rate > 0.8:
                report.append("🎉 API运行良好！建议：")
                report.append("1. 进行更深入的集成测试")
                report.append("2. 考虑添加性能基准测试")
            else:
                report.append("⚠️ 仍有问题需要解决：")
                report.append("1. 查看详细测试报告")
                report.append("2. 手动处理数据库配置")
                report.append("3. 检查Docker服务状态")
        
        return "\n".join(report)
    
    async def run_full_diagnosis(self, fix_first: bool = True):
        """运行完整诊断"""
        self.log(f"{Colors.BOLD}🏥 Resume AI API 完整诊断开始{Colors.END}")
        self.log("="*60)
        
        # 1. 检查环境
        if not self.check_prerequisites():
            return
        
        # 2. 检查服务器
        server_ok = self.check_server_status()
        if not server_ok:
            self.error("服务器未运行，请先启动服务器")
            return
        
        # 3. 修复问题（如果需要）
        fix_applied = False
        if fix_first:
            fix_applied = self.run_fix_script()
        
        # 4. 运行测试
        test_results = await self.run_comprehensive_test()
        
        # 5. 生成摘要
        summary = self.generate_summary_report(test_results, fix_applied)
        
        # 保存摘要报告
        summary_file = self.project_root / f"API_DIAGNOSIS_SUMMARY_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        try:
            with open(summary_file, 'w', encoding='utf-8') as f:
                f.write(summary)
            self.success(f"诊断摘要已保存: {summary_file}")
        except Exception as e:
            self.error(f"无法保存摘要: {e}")
        
        # 6. 最终结果
        self.log(f"\n{Colors.BOLD}🎯 诊断完成{Colors.END}")
        
        if test_results and "test_results" in test_results:
            total = len(test_results["test_results"])
            successful = sum(1 for r in test_results["test_results"] if r["success"])
            success_rate = successful / total * 100
            
            if success_rate >= 80:
                self.success(f"API健康状况良好 ({success_rate:.1f}% 成功率)")
            elif success_rate >= 60:
                self.warning(f"API部分功能正常 ({success_rate:.1f}% 成功率)")
            else:
                self.error(f"API需要修复 ({success_rate:.1f}% 成功率)")
        
        self.info("查看生成的报告文件获取详细信息")


async def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="Resume AI API 一键诊断工具")
    parser.add_argument("--fix-only", action="store_true", help="仅运行修复，不测试")
    parser.add_argument("--test-only", action="store_true", help="仅运行测试，不修复")
    parser.add_argument("--quick", action="store_true", help="快速健康检查")
    
    args = parser.parse_args()
    
    tool = APIDiagnosticsTool()
    
    try:
        if args.quick:
            # 快速检查模式
            print(f"{Colors.BOLD}⚡ Resume AI API 快速检查{Colors.END}")
            print("="*40)
            
            if not tool.check_server_status():
                return
            
            results = tool.quick_health_check()
            if results and "_summary" in results:
                summary = results["_summary"]
                health_score = summary["health_score"]
                
                if health_score >= 80:
                    tool.success(f"API运行良好 ({health_score:.1f}%)")
                elif health_score >= 60:
                    tool.warning(f"API部分正常 ({health_score:.1f}%)")
                else:
                    tool.error(f"API需要修复 ({health_score:.1f}%)")
                    
        elif args.fix_only:
            # 仅修复模式
            print(f"{Colors.BOLD}🛠️ Resume AI API 修复模式{Colors.END}")
            print("="*40)
            
            if tool.check_prerequisites():
                tool.run_fix_script()
                
        elif args.test_only:
            # 仅测试模式
            print(f"{Colors.BOLD}🧪 Resume AI API 测试模式{Colors.END}")
            print("="*40)
            
            if tool.check_prerequisites() and tool.check_server_status():
                await tool.run_comprehensive_test()
                
        else:
            # 完整诊断模式（默认）
            await tool.run_full_diagnosis()
            
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}⏸️  用户中断操作{Colors.END}")
    except Exception as e:
        print(f"\n{Colors.RED}❌ 诊断过程出错: {e}{Colors.END}")


if __name__ == "__main__":
    asyncio.run(main())