# AI 研发管理平台 (AI-Powered R&D Management Platform)

这是一个集成了大语言模型（LLM）的研发管理平台，旨在辅助需求分析、测试用例生成和测试计划制定。

## 功能特性

- **需求管理**：导入需求文档（支持 Word），AI 自动分析并拆分为功能点。
- **测试设计**：基于需求自动生成测试点和测试用例。
- **测试计划**：制定测试计划，关联测试用例，AI 辅助生成计划内容。
- **文件管理**：上传和管理项目相关文档。
- **用户管理**：支持用户注册、登录、角色管理（需进一步完善）。
- **LLM 配置**：可在前端配置 AI 模型参数（如 DashScope API Key）。

## 技术栈

- **后端**：Python, FastAPI, SQLAlchemy, SQLite, DashScope (通义千问 SDK)
- **前端**：Vue 3, Element Plus (使用 CDN 方式加载，无需构建)

## 快速开始

### 1. 环境准备

- Python 3.10+
- 推荐使用虚拟环境

### 2. 后端设置

1. 进入 `backend` 目录：
   ```bash
   cd backend
   ```

2. 创建虚拟环境并激活（可选但推荐）：
   ```bash
   python -m venv .venv
   # Windows
   .venv\Scripts\activate
   # Linux/Mac
   source .venv/bin/activate
   ```

3. 安装依赖：
   ```bash
   pip install -r requirements.txt
   ```

4. 配置环境变量：
   复制 `.env.example` 为 `.env`：
   ```bash
   cp .env.example .env
   # Windows
   copy .env.example .env
   ```
   **注意**：请编辑 `.env` 文件，填入你的 `DASHSCOPE_API_KEY`（阿里云百炼大模型 API Key）。

5. 初始化数据库：
   ```bash
   python init_db.py
   ```

6. 启动服务：
   ```bash
   uvicorn app.main:app --reload
   ```
   服务启动后，**后端同时也托管了前端页面**。

### 3. 访问应用

打开浏览器访问：
`http://localhost:8000`

你将看到登录页面。如果还没有账号，请点击“立即注册”创建一个新账号。

## 开发说明

- **前端开发**：前端代码位于 `frontend/` 目录。由于本项目采用了后端托管前端的模式，修改前端代码后，刷新浏览器即可看到效果（无需单独的前端构建步骤）。
- **后端开发**：后端代码位于 `backend/` 目录。修改代码后，`uvicorn` 会自动重载。

## 目录结构

```
├── backend/            # 后端代码 (FastAPI)
│   ├── app/            # 应用源码
│   ├── uploads/        # 上传文件存储
│   ├── .env.example    # 环境变量示例
│   ├── init_db.py      # 数据库初始化脚本
│   └── requirements.txt # Python 依赖
├── frontend/           # 前端代码 (Vue 3)
│   ├── src/            # Vue 组件和逻辑
│   └── index.html      # 入口文件
└── uploads/            # 根目录上传文件夹 (部分功能可能使用)
```

## 注意事项

- 本项目使用 SQLite 作为数据库，数据文件名为 `sql_app.db`（在 backend 目录下）。
- 请确保后端 `.env` 文件中的 `DASHSCOPE_API_KEY` 配置正确，否则 AI 相关功能无法使用。
