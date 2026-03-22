# DeepResearch

剧场企业报表分析知识库系统 - 基于 AI 的智能报表分析平台

## 项目简介

DeepResearch 是面向剧场市场部门的企业级智能报表分析平台。通过 AI 技术，自动解析剧场运营报表（票房、观众、演出等数据），提取有价值的市场洞察，辅助市场决策。

### 核心功能

- **智能文档解析**：支持 PDF、Word、Excel、CSV 等多种格式，自动提取文本和结构化数据
- **AI 报表分析**：基于 OpenAI GPT-4，生成票房趋势、观众画像、营销建议等洞察
- **对话式交互**：支持连续对话，可关联多个文档进行联合分析
- **企业级认证**：OAuth2 + SSO 单点登录，多设备会话管理
- **知识沉淀**：对话历史和分析结果可追溯、可复用

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端框架 | FastAPI |
| 数据库 | PostgreSQL + Redis |
| ORM | SQLAlchemy 2.0 (异步) |
| 认证 | JWT + OAuth2 |
| AI 服务 | OpenAI API |
| 前端 | 原生 HTML/CSS/JS |
| 部署 | Docker Compose |

## 快速开始

### 环境要求

- Python 3.10+
- PostgreSQL 15+
- Redis 7+

### 本地开发

```bash
# 1. 克隆项目
git clone <repository-url>
cd DeepResearch

# 2. 创建配置文件
cp .env.example .env
# 编辑 .env 文件，配置数据库连接和 OpenAI API Key

# 3. 安装依赖
pip install -r requirements.txt

# 4. 启动服务
python -m uvicorn app.main:app --reload
```

### Docker 部署

```bash
# 启动所有服务
docker-compose up -d

# 查看日志
docker-compose logs -f web
```

### 访问地址

- 登录页面：http://localhost:8000/static/login.html
- 主界面：http://localhost:8000/static/index.html
- API 文档：http://localhost:8000/docs

## 项目结构

```
DeepResearch/
├── app/                      # 应用主目录
│   ├── api/                  # API 路由
│   │   ├── auth.py          # 认证接口
│   │   ├── sessions.py      # 会话管理
│   │   ├── conversations.py # 对话管理
│   │   ├── documents.py     # 文档管理
│   │   ├── analysis.py      # 分析接口
│   │   ├── users.py         # 用户管理
│   │   └── websocket.py     # WebSocket
│   ├── core/                 # 核心模块
│   │   └── security.py      # 安全工具
│   ├── models/               # 数据模型
│   │   ├── models.py        # ORM 模型
│   │   └── schemas.py       # Pydantic 模型
│   ├── services/             # 业务服务
│   │   ├── ai_service.py    # AI 服务
│   │   └── document_processor.py
│   ├── static/               # 前端静态文件
│   │   ├── css/
│   │   ├── js/
│   │   ├── login.html
│   │   └── index.html
│   ├── config.py
│   ├── database.py
│   └── main.py
├── spec/                     # 项目规格文档
│   ├── 01-overview.md       # 项目概述
│   ├── 02-requirements.md   # 功能需求
│   ├── 03-api-spec.md       # API 规格
│   ├── 04-data-model.md     # 数据模型
│   ├── 05-development-guide.md # 开发指南
│   └── 06-frontend-design.md # 前端设计规范
├── uploads/                  # 上传文件存储
├── requirements.txt
├── docker-compose.yml
├── Dockerfile
├── start.bat
└── start.sh
```

## 配置说明

主要环境变量（在 `.env` 文件中配置）：

| 变量 | 说明 | 默认值 |
|------|------|--------|
| DATABASE_URL | PostgreSQL 连接串 | postgresql+asyncpg://... |
| REDIS_URL | Redis 连接串 | redis://localhost:6379/0 |
| SECRET_KEY | JWT 密钥 | (需修改) |
| OPENAI_API_KEY | OpenAI API 密钥 | (必填) |
| OPENAI_MODEL | 使用的模型 | gpt-4-turbo-preview |
| SSO_ENABLED | 是否启用 SSO | false |
| OAUTH2_* | OAuth2 配置 | - |

## API 概览

### 认证

```
POST /api/auth/login      # 登录
POST /api/auth/logout     # 登出
POST /api/auth/refresh    # 刷新 Token
GET  /api/auth/me         # 当前用户信息
GET  /api/auth/sso/authorize  # SSO 授权
```

### 文档

```
POST /api/documents/upload    # 上传文档
GET  /api/documents/          # 文档列表
GET  /api/documents/{id}      # 文档详情
DELETE /api/documents/{id}    # 删除文档
```

### 分析

```
POST /api/analysis/analyze    # 分析文档
POST /api/analysis/chat       # 对话问答
```

### 对话

```
GET  /api/conversations/      # 对话列表
POST /api/conversations/      # 创建对话
GET  /api/conversations/{id}  # 对话详情
```

详细 API 文档请访问 `/docs` 或查看 [spec/03-api-spec.md](spec/03-api-spec.md)。

## 开发指南

详细的开发规范和指南请参考 [spec/](spec/) 目录：

- [项目概述](spec/01-overview.md)
- [功能需求](spec/02-requirements.md)
- [API 规格](spec/03-api-spec.md)
- [数据模型](spec/04-data-model.md)
- [开发指南](spec/05-development-guide.md)
- [前端设计规范](spec/06-frontend-design.md)

## 许可证

MIT License
