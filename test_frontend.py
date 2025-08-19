#!/usr/bin/env python3
"""
简单的前端测试脚本
测试前端是否可以正常启动
"""

import sys
import os

# 添加frontend目录到Python路径
frontend_path = os.path.join(os.path.dirname(__file__), 'frontend')
sys.path.insert(0, frontend_path)

def test_imports():
    """测试所有主要模块的导入"""
    print("🧪 测试前端模块导入...")
    
    try:
        # 测试配置
        from config.settings import get_settings
        settings = get_settings()
        print("✅ 配置模块导入成功")
        
        # 测试核心模块
        from core.logging import get_logger
        from core.state import state_manager
        from core.exceptions import FrontendError, APIError
        print("✅ 核心模块导入成功")
        
        # 测试数据模型
        from models.api import APIResponse
        from models.ui import ComponentState
        print("✅ 数据模型导入成功")
        
        # 测试工具函数
        from utils.validators import FileValidator
        from utils.formatters import format_file_size
        print("✅ 工具函数导入成功")
        
        # 测试组件
        from components.error_boundary import render_error_message
        from components.file_uploader import render_file_uploader
        print("✅ UI组件导入成功")
        
        print("\n🎉 所有模块导入测试通过！")
        return True
        
    except ImportError as e:
        print(f"❌ 导入失败: {e}")
        return False
    except Exception as e:
        print(f"❌ 其他错误: {e}")
        return False

def test_basic_functionality():
    """测试基本功能"""
    print("\n🔧 测试基本功能...")
    
    try:
        from utils.formatters import format_file_size, format_percentage
        from utils.validators import FileValidator
        
        # 测试格式化函数
        size_str = format_file_size(1024 * 1024)  # 1MB
        assert "1.0 MB" in size_str
        print(f"✅ 文件大小格式化: {size_str}")
        
        percentage_str = format_percentage(75.5)
        assert "75.5%" in percentage_str
        print(f"✅ 百分比格式化: {percentage_str}")
        
        # 测试验证器
        validator = FileValidator()
        print("✅ 文件验证器创建成功")
        
        print("🎉 基本功能测试通过！")
        return True
        
    except Exception as e:
        print(f"❌ 功能测试失败: {e}")
        return False

def test_configuration():
    """测试配置系统"""
    print("\n⚙️ 测试配置系统...")
    
    try:
        from config.settings import get_settings
        
        settings = get_settings()
        
        print(f"✅ 环境: {settings.environment}")
        print(f"✅ API地址: {settings.api.base_url}")
        print(f"✅ 最大文件大小: {settings.upload.max_file_size_mb}MB")
        print(f"✅ 允许的文件格式: {', '.join(settings.upload.allowed_extensions)}")
        
        print("🎉 配置系统测试通过！")
        return True
        
    except Exception as e:
        print(f"❌ 配置测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("=" * 60)
    print("🚀 Resume AI Frontend 测试")
    print("=" * 60)
    
    # 检查Python版本
    print(f"Python版本: {sys.version}")
    print(f"前端路径: {frontend_path}")
    print()
    
    all_passed = True
    
    # 运行各项测试
    all_passed &= test_imports()
    all_passed &= test_configuration()
    all_passed &= test_basic_functionality()
    
    print("\n" + "=" * 60)
    if all_passed:
        print("🎉 所有测试通过！前端准备就绪。")
        print("\n📝 接下来的步骤:")
        print("1. 安装依赖: pip install -r frontend/requirements.txt")
        print("2. 启动后端: cd .. && make dev")
        print("3. 启动前端: cd frontend && streamlit run main.py")
        print("4. 浏览器访问: http://localhost:8501")
    else:
        print("❌ 部分测试失败，请检查错误信息")
    print("=" * 60)

if __name__ == "__main__":
    main()