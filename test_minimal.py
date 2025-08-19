#!/usr/bin/env python3
"""
最小化前端测试 - 验证核心功能
"""

import os
import sys

# 进入frontend目录
frontend_dir = os.path.join(os.path.dirname(__file__), 'frontend')
os.chdir(frontend_dir)
sys.path.insert(0, frontend_dir)

def test_core_imports():
    """测试核心模块导入"""
    print("🧪 测试核心模块导入...")
    
    try:
        # 测试配置 (这个最容易出问题)
        print("  - 测试配置模块...")
        from config.settings import get_settings
        settings = get_settings()
        print(f"    ✅ 配置加载成功 (环境: {settings.environment})")
        
        # 测试日志
        print("  - 测试日志模块...")
        from core.logging import get_logger
        logger = get_logger(__name__)
        print("    ✅ 日志模块导入成功")
        
        # 测试状态管理
        print("  - 测试状态管理...")
        from core.state import state_manager
        print("    ✅ 状态管理导入成功")
        
        # 测试异常处理
        print("  - 测试异常处理...")
        from core.exceptions import FrontendError
        print("    ✅ 异常处理导入成功")
        
        print("🎉 所有核心模块导入成功！")
        return True
        
    except ImportError as e:
        print(f"    ❌ 导入失败: {e}")
        print(f"    💡 可能需要安装依赖: pip install -r requirements.txt")
        return False
    except Exception as e:
        print(f"    ❌ 其他错误: {e}")
        return False

def test_minimal_functionality():
    """测试最小功能"""
    print("\n🔧 测试基本功能...")
    
    try:
        from utils.formatters import format_file_size, format_percentage
        
        # 测试格式化
        size = format_file_size(1024 * 1024)
        pct = format_percentage(75.5)
        print(f"  ✅ 格式化测试: {size}, {pct}")
        
        return True
        
    except Exception as e:
        print(f"  ❌ 功能测试失败: {e}")
        return False

def show_status():
    """显示状态信息"""
    print("\n📊 环境状态:")
    print(f"  Python版本: {sys.version.split()[0]}")
    print(f"  工作目录: {os.getcwd()}")
    print(f"  文件列表: {len(os.listdir('.'))} 个文件")
    
    # 检查关键文件
    key_files = ['main.py', 'requirements.txt', '.env.example']
    for file in key_files:
        status = "✅" if os.path.exists(file) else "❌"
        print(f"  {status} {file}")

def main():
    print("=" * 50)
    print("🚀 Resume AI Frontend 最小测试")
    print("=" * 50)
    
    show_status()
    
    success = True
    success &= test_core_imports()
    success &= test_minimal_functionality()
    
    print("\n" + "=" * 50)
    if success:
        print("🎉 测试通过！前端基础功能正常")
        print("\n📝 下一步:")
        print("1. 安装依赖: pip install -r requirements.txt")
        print("2. 启动前端: streamlit run main.py")
        print("3. 访问: http://localhost:8501")
    else:
        print("❌ 测试失败，请检查错误信息")
        print("\n🔧 常见解决方案:")
        print("1. pip install pydantic pydantic-settings")
        print("2. pip install streamlit")
        print("3. 检查Python版本 >= 3.8")
    print("=" * 50)

if __name__ == "__main__":
    main()