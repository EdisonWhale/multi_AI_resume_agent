# Resume AI Frontend

Enterprise-grade Streamlit frontend for Resume AI backend system.

## 🚀 快速开始

### 1. 安装依赖

```bash
cd frontend
pip install -r requirements.txt
```

### 2. 配置环境

```bash
# 复制环境配置模板
cp .env.example .env

# 编辑 .env 文件，设置后端API地址
# 默认配置适用于本地开发环境
```

### 3. 启动后端服务

```bash
# 在项目根目录
cd ..
make dev  # 启动完整的后端服务栈
```

### 4. 启动前端

```bash
# 回到frontend目录
cd frontend
streamlit run main.py
```

### 5. 访问应用

浏览器访问: http://localhost:8501

## 🔧 核心功能

### 文件上传
- 拖拽上传支持
- 多格式支持 (PDF, DOCX, TXT, 图片)
- 文件验证和大小限制
- 实时文件预览

### 工作流跟踪
- 实时进度监控
- 详细步骤显示
- 自动刷新选项
- 错误处理和恢复

### 结果展示
- 综合评分显示
- 详细分析结果
- 优化建议列表
- 多格式导出选项

### 控制面板
- 系统状态监控
- 使用统计展示
- 最近活动记录
- 快速操作入口

## ⚙️ 主要配置

```bash
# API配置
API__BASE_URL=http://localhost:8000
API__TIMEOUT_SECONDS=30

# 上传配置
UPLOAD__MAX_FILE_SIZE_MB=10
UPLOAD__ALLOWED_EXTENSIONS=["pdf","docx","txt","png","jpg","jpeg"]

# 安全配置
SECURITY__SESSION_TIMEOUT_MINUTES=60
```

## 🧪 功能验证

运行测试脚本验证前端是否正常：

```bash
# 在项目根目录
python test_frontend.py
```

## 🔄 React迁移就绪

前端架构设计完全考虑React迁移：
- 组件化设计可直接转换
- 状态管理器可替换为Redux/Zustand  
- API客户端兼容React Query/SWR
- TypeScript类型定义兼容

## 📁 核心文件说明

- `main.py` - 应用入口，处理路由和全局配置
- `config/settings.py` - 环境配置管理
- `services/api_client.py` - API客户端，包含熔断器和重试逻辑
- `components/file_uploader.py` - 文件上传组件
- `pages/` - 各功能页面组件
- `utils/` - 验证、格式化等工具函数

## 🚀 现在就可以测试！

1. **安装依赖**: `pip install -r frontend/requirements.txt`
2. **启动后端**: `make dev` (在项目根目录)
3. **启动前端**: `streamlit run main.py` (在frontend目录)
4. **开始使用**: 浏览器访问 http://localhost:8501

企业级代码质量，完整功能实现，React迁移就绪！