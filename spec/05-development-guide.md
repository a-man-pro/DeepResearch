# 开发指南

## 技术栈

### 后端
- **框架**：FastAPI 0.109+
- **数据库**：PostgreSQL 15+ (异步驱动 asyncpg)
- **缓存**：Redis 7+
- **ORM**：SQLAlchemy 2.0 (异步模式)
- **认证**：python-jose (JWT) + passlib (bcrypt)
- **AI**：OpenAI API
- **文档处理**：pypdf, python-docx, openpyxl, pandas

### 前端
- **技术**：原生 HTML5 + CSS3 + JavaScript (ES6+)
- **设计**：现代化浅色主题，无衬线字体
- **通信**：Fetch API + WebSocket

## 项目结构

```
DeepResearch/
├── app/
│   ├── api/                 # API路由层
│   │   ├── auth.py         # 认证相关
│   │   ├── sessions.py     # 会话管理
│   │   ├── conversations.py # 对话管理
│   │   ├── documents.py    # 文档管理
│   │   ├── analysis.py     # 分析服务
│   │   ├── users.py        # 用户管理
│   │   └── websocket.py    # WebSocket
│   ├── core/
│   │   └── security.py     # 安全工具
│   ├── models/
│   │   ├── models.py       # ORM模型
│   │   └── schemas.py      # Pydantic模型
│   ├── services/
│   │   ├── ai_service.py   # AI服务
│   │   └── document_processor.py # 文档处理
│   ├── static/             # 前端静态文件
│   │   ├── css/
│   │   ├── js/
│   │   ├── login.html
│   │   └── index.html
│   ├── config.py           # 配置管理
│   ├── database.py         # 数据库连接
│   └── main.py             # 应用入口
├── spec/                   # 项目规格文档
├── uploads/                # 上传文件存储
├── requirements.txt
├── docker-compose.yml
└── Dockerfile
```

## 开发规范

### 代码风格
- 使用 Python 3.10+ 特性（类型注解、async/await）
- 遵循 PEP 8 编码规范
- 函数和类添加类型注解
- 不添加注释（除非用户明确要求）

### API设计原则
- RESTful 风格
- 统一响应格式
- 完善的错误处理
- 版本化路由（/api/）

### 数据库操作
- 使用异步会话 (AsyncSession)
- 事务管理使用上下文管理器
- 避免N+1查询（使用 selectinload）

### 安全要求
- 密码必须加密存储
- JWT Token 设置合理过期时间
- 敏感配置使用环境变量
- 文件上传验证类型和大小

## 本地开发

### 环境准备
```bash
# 1. 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置环境变量
cp .env.example .env
# 编辑 .env 文件

# 4. 启动数据库
docker-compose up -d db redis

# 5. 启动服务
python -m uvicorn app.main:app --reload
```

### 测试账号
首次启动后可通过 `/api/auth/register` 创建账号，或配置SSO登录。

## 部署指南

### Docker部署
```bash
docker-compose up -d
```

### 生产配置要点
1. 修改 `SECRET_KEY` 为强随机字符串
2. 配置 HTTPS
3. 设置 `DEBUG=false`
4. 配置数据库备份
5. 设置日志收集

## 常见问题

### Q: 文档处理失败？
A: 检查文件格式是否支持，查看日志中的错误信息。

### Q: AI分析无响应？
A: 检查 OPENAI_API_KEY 是否正确配置，网络是否可达。

### Q: SSO登录失败？
A: 检查 OAuth2 配置参数，确保回调地址正确。
