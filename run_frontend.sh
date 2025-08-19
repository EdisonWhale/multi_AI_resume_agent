#!/bin/bash

# Resume AI Frontend 启动脚本

set -e

echo "🚀 Resume AI Frontend 启动脚本"
echo "================================"

# 检查Python版本
python_version=$(python3 --version 2>&1)
echo "Python版本: $python_version"

# 进入frontend目录
cd frontend

# 检查是否已安装依赖
if [ ! -d ".venv" ]; then
    echo "📦 创建虚拟环境..."
    python3 -m venv .venv
fi

echo "🔧 激活虚拟环境..."
source .venv/bin/activate

echo "📥 安装/更新依赖..."
pip install --upgrade pip
pip install -r requirements.txt

# 检查环境配置
if [ ! -f ".env" ]; then
    echo "⚙️ 创建环境配置..."
    cp .env.example .env
    echo "✅ 已创建 .env 文件，使用默认配置"
fi

echo "🧪 测试基本导入..."
python3 -c "
try:
    from config.settings import get_settings
    settings = get_settings()
    print('✅ 配置模块测试通过')
    print(f'API地址: {settings.api.base_url}')
    print(f'环境: {settings.environment}')
except Exception as e:
    print(f'❌ 导入测试失败: {e}')
    exit(1)
"

echo ""
echo "🎉 前端准备完成！"
echo ""
echo "启动命令:"
echo "  cd frontend"
echo "  source .venv/bin/activate"
echo "  streamlit run main.py"
echo ""
echo "访问地址: http://localhost:8501"
echo ""
echo "注意: 请确保后端服务已启动 (make dev)"