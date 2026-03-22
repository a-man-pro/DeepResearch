# API 接口规格

## 基础信息
- 基础路径：`/api`
- 认证方式：Bearer Token (JWT)
- 内容类型：`application/json`

## 1. 认证接口 `/api/auth`

### POST /login
用户登录

**请求体：**
```json
{
  "username": "string",
  "password": "string"
}
```

**响应：**
```json
{
  "access_token": "string",
  "refresh_token": "string",
  "token_type": "bearer",
  "expires_in": 1800
}
```

### POST /refresh
刷新Token

**请求体：**
```json
{
  "refresh_token": "string"
}
```

### POST /logout
退出登录（需要认证）

### GET /me
获取当前用户信息（需要认证）

### GET /sso/authorize
获取SSO授权URL

### GET /sso/callback
SSO回调处理

### POST /register
用户注册

## 2. 会话接口 `/api/sessions`

### GET /
获取用户所有会话

### GET /active
获取活跃会话

### DELETE /{session_id}
撤销指定会话

### DELETE /
撤销所有会话

### PUT /{session_id}/activity
更新会话活动时间

## 3. 对话接口 `/api/conversations`

### GET /
获取对话列表

**查询参数：**
- `archived`: boolean (可选)
- `starred`: boolean (可选)
- `skip`: int (默认0)
- `limit`: int (默认20)

### POST /
创建对话

**请求体：**
```json
{
  "title": "string",
  "description": "string"
}
```

### GET /{conversation_id}
获取对话详情（含消息）

### PUT /{conversation_id}
更新对话

### DELETE /{conversation_id}
删除对话

### GET /{conversation_id}/messages
获取对话消息

### DELETE /{conversation_id}/messages
清空对话消息

## 4. 文档接口 `/api/documents`

### POST /upload
上传文档

**请求：** multipart/form-data
- `file`: File

### GET /
获取文档列表

**查询参数：**
- `status`: DocumentStatus (可选)
- `type`: DocumentType (可选)
- `skip`: int
- `limit`: int

### GET /{document_id}
获取文档详情

### DELETE /{document_id}
删除文档

### POST /{document_id}/reprocess
重新处理文档

### POST /{document_id}/attach/{conversation_id}
关联文档到对话

### DELETE /{document_id}/detach/{conversation_id}
取消关联

## 5. 分析接口 `/api/analysis`

### POST /analyze
分析文档

**请求体：**
```json
{
  "document_id": "string",
  "analysis_type": "general",
  "custom_prompt": "string"
}
```

**响应：**
```json
{
  "document_id": "string",
  "analysis_type": "string",
  "summary": "string",
  "key_insights": ["string"],
  "recommendations": ["string"],
  "data_points": {},
  "created_at": "datetime"
}
```

### GET /{document_id}/result
获取分析结果

### POST /chat
对话式问答

**请求体：**
```json
{
  "conversation_id": "string",
  "message": "string",
  "document_ids": ["string"],
  "stream": false
}
```

## 6. 用户接口 `/api/users`

### GET /
获取用户列表（管理员）

### GET /{user_id}
获取用户详情

### PUT /{user_id}
更新用户信息

### DELETE /{user_id}
删除用户（管理员）

### PUT /{user_id}/role
更新用户角色（管理员）

### PUT /{user_id}/activate
激活用户（管理员）

### PUT /{user_id}/deactivate
禁用用户（管理员）

## 7. WebSocket `/ws/chat/{token}`

实时对话流式输出

**消息格式：**
```json
{
  "type": "chunk|done|error",
  "content": "string",
  "message_id": "string"
}
```
