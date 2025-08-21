# 🚀 Resume AI v1.2 - 快速启动指南

## 📋 前置要求

### 必需条件
- **Python 3.11+** 
- **PostgreSQL** (数据库) - v1.2架构核心
- **OpenAI API Key** (从 https://platform.openai.com/api-keys 获取) - 可选，用于完整LLM功能

### v1.2 架构说明
- ✅ **PostgreSQL-only**: 使用PostgresSaver + PostgresStore
- ✅ **LangGraph v0.6**: ThreadSupervisor + Workers模式
- ✅ **Thread-based API**: 单一对话入口 `/threads/{id}/chat`
- ❌ **不需要**: Redis、Qdrant、MinIO等外部服务

## ⚡ 快速启动 (5分钟)

### 1. 配置环境

```bash
# 1. 复制环境配置文件
cp .env.example .env

# 2. 编辑 .env 文件，配置必需项目
# DATABASE_URL="postgresql+asyncpg://postgres:password@localhost:5432/resume_ai"
# OPENAI_API_KEY="sk-your-openai-api-key-here"  # 可选
```

### 2. 启动服务 (Docker推荐)

```bash
# 使用Docker启动PostgreSQL和API
make dev

# 或者手动启动
docker-compose up -d
make migrate
```

### 3. 验证v1.2安装

```bash
# 测试v1.2核心组件
python test_v12_simple.py

# 测试完整工作流 (需要OpenAI key)
python test_v12_workflow.py
```

### 4. 访问服务

服务器启动后，访问以下链接：

- **API文档**: http://localhost:8000/docs
- **健康检查**: http://localhost:8000/health
- **数据库管理**: http://localhost:8080

## 🧪 测试 v1.2 API

### 基础测试

```bash
# 运行v1.2组件测试
python test_v12_simple.py

# 运行完整工作流测试 (需要OpenAI key)
python test_v12_workflow.py
```

### 手动测试v1.2 API

#### 1. 健康检查
```bash
curl http://localhost:8000/health
```

#### 2. 创建对话线程
```bash
curl -X POST "http://localhost:8000/threads/" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "test_user",
    "job_description": "Senior Python Developer with FastAPI experience",
    "user_preferences": {
      "tone": "professional",
      "industry": "technology"
    }
  }'
```

#### 3. 与AI对话
```bash
# 使用上一步返回的 thread_id
curl -X POST "http://localhost:8000/threads/{thread_id}/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "请优化我的简历要点，增加量化数据"
  }'
```

#### 4. 查看线程状态
```bash
curl "http://localhost:8000/threads/{thread_id}"
```

## 📁 v1.2 消息测试

### 准备测试简历内容
创建一个简单的简历文件 `test_resume.txt`:

```
张三
软件工程师
邮箱: zhangsan@example.com

工作经验:
- Tech Corp高级开发工程师 (2020-2023)
- 开发Python应用程序
- 领导5人开发团队

技能:
Python, JavaScript, React, AWS, Docker
```

### 对话测试
```bash
# 发送简历内容进行优化
curl -X POST "http://localhost:8000/threads/{thread_id}/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "这是我的简历内容，请帮助优化：张三\\n软件工程师\\n开发Python应用程序，领导5人团队"
  }'
```

## 🔧 v1.2 配置选项

### 基础配置 (.env)

```bash
# 必需配置 (v1.2)
DATABASE_URL="postgresql+asyncpg://postgres:password@localhost:5432/resume_ai"
LANGGRAPH_CHECKPOINTER="postgres"
LANGGRAPH_STORE_TYPE="postgres"

# 可选配置
OPENAI_API_KEY="sk-your-actual-api-key"  # 用于完整LLM功能
OPENAI_MODEL="gpt-4o"  # 或 "gpt-4o-mini" 节省成本
DEBUG=true
LOG_LEVEL="INFO"
```

### 模型选择建议

| 模型 | 成本 | 质量 | 推荐用途 |
|------|------|------|----------|
| `gpt-4o-mini` | 💰 低 | ⭐⭐⭐ | 开发测试 |
| `gpt-4o` | 💰💰 中 | ⭐⭐⭐⭐⭐ | 生产环境 |
| 无API Key | 免费 | ⭐⭐ | 架构测试 |

## 🎯 常见问题

### Q: 服务器启动失败
```bash
# 检查 Python 版本
python --version  # 需要 3.11+

# 检查PostgreSQL连接
docker-compose ps postgres

# 检查依赖安装
pip install -e .[dev]
```

### Q: v1.2 组件测试失败
```bash
# 运行基础组件测试
python test_v12_simple.py

# 检查数据库迁移
make migrate

# 查看详细错误
python test_v12_workflow.py
```

### Q: 线程创建失败
- 确保PostgreSQL正在运行
- 运行数据库迁移: `make migrate`
- 检查LangGraph配置: `LANGGRAPH_CHECKPOINTER=postgres`

## 📊 v1.2 API 端点总览

| 端点 | 方法 | 描述 |
|------|------|------|
| `/health` | GET | 健康检查 |
| `/threads/` | POST | 创建对话线程 |
| `/threads/{id}/chat` | POST | 发送消息 (主要入口) |
| `/threads/{id}` | GET | 查看线程状态 |
| `/threads/{id}/confirm` | POST | 确认HITL操作 |
| `/threads/{id}/export` | POST | 导出最终简历 |

## 🔄 v1.2 工作流程

```
用户消息 → 意图分析 → 命令路由 → Worker执行 → 线程更新 → 响应
                        |
        ┌───────────────┼───────────────┐
        v               v               v
   [BulletPolisher] [ATS Matcher] [JD Parser]
   (简历优化)       (匹配评分)     (内容解析)
```

每个Worker都有详细的执行状态和结果反馈。

## 🆘 获取帮助

### 查看v1.2日志
```bash
# 查看API日志
docker-compose logs -f api

# 查看PostgreSQL日志
docker-compose logs postgres

# 详细调试模式
LOG_LEVEL=DEBUG make dev
```

### 常用v1.2调试命令
```bash
# 检查v1.2配置
python -c "from src.resume_ai.core.config import settings; print(f'DB: {settings.database.url}'); print(f'LangGraph: {settings.langgraph.checkpointer}')"

# 测试PostgreSQL连接
python -c "
import asyncio
from src.resume_ai.services.database import check_database_health
asyncio.run(check_database_health())
"

# 测试LangGraph组件
python test_v12_simple.py
```

## 🎉 v1.2成功标志

看到以下输出说明v1.2启动成功：

```
✅ PostgreSQL connected
✅ LangGraph v0.6 initialized
✅ ThreadSupervisor ready
✅ Workers registered: BulletPolisher, ATSMatcher, Parser
🚀 Resume AI v1.2 server ready...
📍 API: http://localhost:8000
📖 Docs: http://localhost:8000/docs
📊 Threads: http://localhost:8000/docs#/threads
```

**恭喜！Resume AI v1.2 已成功启动，支持PostgreSQL-only架构和Thread-based对话！** 🚀