# 🚀 Resume AI - 快速启动指南

## 📋 前置要求

### 必需条件
- **Python 3.11+** 
- **OpenAI API Key** (从 https://platform.openai.com/api-keys 获取)

### 可选条件 (用于完整功能)
- **PostgreSQL** (数据库)
- **Qdrant** (向量数据库)
- **Redis** (缓存)

## ⚡ 快速启动 (5分钟)

### 1. 配置环境

```bash
# 1. 复制环境配置文件
cp .env.example .env

# 2. 编辑 .env 文件，添加你的 OpenAI API Key
# 将 OPENAI_API_KEY="sk-your-openai-api-key-here" 
# 替换为你的真实 API Key
```

### 2. 安装依赖

```bash
# 安装项目依赖
pip install -e .[dev]
```

### 3. 启动服务器

```bash
# 方式1: 使用快速启动脚本 (推荐)
python start.py

# 方式2: 手动启动
uvicorn src.resume_ai.api.app:app --reload --host 0.0.0.0 --port 8000
```

### 4. 验证安装

服务器启动后，访问以下链接：

- **API文档**: http://localhost:8000/docs
- **健康检查**: http://localhost:8000/health
- **备用文档**: http://localhost:8000/redoc

## 🧪 测试 API

### 基础测试

```bash
# 运行基础测试
python test_api.py

# 运行完整工作流测试 (需要等待)
python test_api.py --full --wait
```

### 手动测试

#### 1. 健康检查
```bash
curl http://localhost:8000/health
```

#### 2. 测试简历优化工作流
```bash
curl -X POST "http://localhost:8000/api/v1/workflow/start" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer test-token" \
  -d '{
    "resume_text": "John Doe\nSoftware Engineer\nPython, React, AWS experience",
    "job_text": "Looking for Senior Python Developer with React and AWS experience",
    "workflow_config": {
      "enable_human_review": false,
      "strictness_level": "standard"
    }
  }'
```

#### 3. 查看工作流状态
```bash
# 使用上一步返回的 workflow_id
curl "http://localhost:8000/api/v1/workflow/{workflow_id}" \
  -H "Authorization: Bearer test-token"
```

## 📁 文件上传测试

### 准备测试文件
创建一个简单的简历文件 `test_resume.txt`:

```
John Doe
Software Engineer
Email: john@example.com

Experience:
- Senior Developer at Tech Corp (2020-2023)
- Developed Python applications
- Led team of 5 developers

Skills:
Python, JavaScript, React, AWS, Docker
```

### 上传测试
```bash
# 使用测试脚本
python test_api.py --upload test_resume.txt --wait

# 或使用 curl
curl -X POST "http://localhost:8000/api/v1/workflow/upload" \
  -H "Authorization: Bearer test-token" \
  -F "file=@test_resume.txt" \
  -F "job_description=Senior Python Developer position"
```

## 🔧 配置选项

### 基础配置 (.env)

```bash
# 必需配置
OPENAI_API_KEY="sk-your-actual-api-key"
OPENAI_MODEL="gpt-4o"  # 或 "gpt-4o-mini" 节省成本

# 可选配置
DEBUG=true
LOG_LEVEL="INFO"
PORT=8000
```

### 模型选择建议

| 模型 | 成本 | 质量 | 推荐用途 |
|------|------|------|----------|
| `gpt-4o-mini` | 💰 低 | ⭐⭐⭐ | 开发测试 |
| `gpt-4o` | 💰💰 中 | ⭐⭐⭐⭐⭐ | 生产环境 |
| `gpt-5` | 💰💰💰 高 | ⭐⭐⭐⭐⭐ | 最高质量 |

## 🎯 常见问题

### Q: 服务器启动失败
```bash
# 检查 Python 版本
python --version  # 需要 3.11+

# 检查依赖安装
pip install -e .[dev]

# 检查端口占用
lsof -i :8000
```

### Q: OpenAI API 错误
```bash
# 检查 API Key 配置
grep OPENAI_API_KEY .env

# 测试 API 连接
python test_api.py
```

### Q: 工作流执行缓慢
- 使用 `gpt-4o-mini` 模型加速
- 禁用 human review: `"enable_human_review": false`
- 减少优化重点: `"optimization_focus": ["ats_optimization"]`

## 📊 API 端点总览

| 端点 | 方法 | 描述 |
|------|------|------|
| `/health` | GET | 健康检查 |
| `/api/v1/workflow/start` | POST | 启动文本工作流 |
| `/api/v1/workflow/upload` | POST | 上传文件工作流 |
| `/api/v1/workflow/{id}` | GET | 查看工作流状态 |
| `/api/v1/workflow/{id}/pause` | POST | 暂停工作流 |
| `/api/v1/workflow/{id}/cancel` | DELETE | 取消工作流 |

## 🔄 工作流程

```
📄 简历输入 → 🔍 解析分析 → 📊 ATS匹配 → 👥 HR评估 → ✍️ 重写优化 → 🔎 事实检查 → ✅ 输出结果
```

每个步骤都有详细的进度反馈和结果数据。

## 🆘 获取帮助

### 查看日志
```bash
# 启动时添加详细日志
LOG_LEVEL=DEBUG python start.py

# 查看特定组件日志
grep "OpenAI" logs/app.log
```

### 常用调试命令
```bash
# 检查所有环境变量
python -c "from dotenv import load_dotenv; load_dotenv(); import os; print(dict(os.environ))"

# 测试 OpenAI 连接
python -c "
import asyncio
from src.resume_ai.services.llm import OpenAIService
async def test():
    service = OpenAIService()
    result = await service.async_completion('Hello')
    print(result)
asyncio.run(test())
"
```

## 🎉 成功标志

看到以下输出说明启动成功：

```
✅ Python 3.11
✅ OpenAI API key configured  
✅ Dependencies installed
🚀 Starting Resume AI server...
📍 Server will be available at: http://localhost:8000
📖 API documentation: http://localhost:8000/docs
```

**恭喜！Resume AI 已成功启动并可以开始处理简历优化请求！** 🚀