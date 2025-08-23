# Resume AI Frontend

AI驱动的简历优化平台前端应用，使用现代React技术栈构建。

## 技术栈

- **React 18** - 现代React框架
- **TypeScript** - 类型安全的JavaScript
- **Vite** - 快速构建工具
- **Tailwind CSS** - 实用优先的CSS框架
- **React Router** - 客户端路由
- **Zustand** - 轻量级状态管理
- **React Query** - 服务端状态管理
- **Axios** - HTTP客户端
- **Lucide React** - 现代图标库

## 核心功能

- 📤 **文件上传** - 支持PDF、DOCX、TXT格式简历上传
- 💬 **AI对话** - 与AI助手实时对话优化简历
- 📊 **结果展示** - 多维度展示优化结果和建议
- 📈 **数据仪表板** - 查看优化历史和统计数据
- 🎨 **响应式设计** - 适配桌面和移动设备

## 快速开始

### 安装依赖

```bash
npm install
```

### 开发模式

```bash
npm run dev
```

### 构建生产版本

```bash
npm run build
```

### 预览构建结果

```bash
npm run preview
```

## 项目结构

```
src/
├── components/          # 可复用组件
│   ├── AppProvider.tsx  # 全局状态提供者
│   ├── FileUpload.tsx   # 文件上传组件
│   ├── Layout.tsx       # 页面布局组件
│   ├── LoadingSpinner.tsx # 加载动画组件
│   └── ProgressIndicator.tsx # 进度指示器
├── hooks/              # 自定义React Hooks
├── pages/              # 页面组件
│   ├── Landing.tsx     # 首页
│   ├── Upload.tsx      # 上传页面
│   ├── Chat.tsx        # 对话页面
│   ├── Results.tsx     # 结果页面
│   └── Dashboard.tsx   # 仪表板页面
├── services/           # API服务层
│   └── api.ts          # API客户端
├── stores/             # 状态管理
│   ├── appStore.ts     # 应用状态Store
│   └── index.ts        # Store导出
├── types/              # TypeScript类型定义
│   └── api.ts          # API类型定义
├── App.tsx             # 应用根组件
├── main.tsx            # 应用入口点
└── index.css           # 全局样式
```

## 状态管理

使用Zustand进行状态管理，包括：

- **用户偏好** - 主题、语言等设置
- **上传状态** - 文件上传进度和状态
- **UI状态** - 侧边栏、在线状态等
- **错误处理** - 全局错误状态管理

## 样式系统

基于Tailwind CSS构建的设计系统：

- **组件类** - 可复用的UI组件样式
- **工具类** - 快速样式调整
- **响应式设计** - 移动优先的响应式布局
- **动画效果** - 流畅的交互动画

## API集成

通过React Query管理服务端状态：

- **Thread管理** - 创建和管理对话线程
- **文件上传** - 支持进度跟踪的文件上传
- **实时对话** - 与AI助手的实时交互
- **结果导出** - 多格式结果导出

## 开发规范

- 使用TypeScript确保类型安全
- 遵循React Hooks最佳实践
- 组件采用函数式编程风格
- 统一的代码格式化和ESLint配置

## 后端集成

前端通过配置的代理与FastAPI后端通信：

- 开发环境：`http://localhost:8000`
- API路径：`/api/*`
- 支持文件上传和WebSocket连接

## 浏览器支持

- Chrome/Edge 90+
- Firefox 90+
- Safari 14+
- 移动设备浏览器

## 许可证

MIT License