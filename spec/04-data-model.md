# 数据模型规格

## 1. User (用户)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | String(36) | UUID主键 |
| username | String(100) | 用户名，唯一 |
| email | String(255) | 邮箱，唯一 |
| hashed_password | String(255) | 加密密码 |
| full_name | String(200) | 全名 |
| role | Enum | 角色：admin/analyst/viewer |
| department | String(100) | 部门 |
| is_active | Boolean | 是否激活 |
| is_superuser | Boolean | 是否超级管理员 |
| sso_id | String(255) | SSO标识 |
| sso_provider | String(50) | SSO提供商 |
| avatar_url | String(500) | 头像URL |
| created_at | DateTime | 创建时间 |
| updated_at | DateTime | 更新时间 |
| last_login_at | DateTime | 最后登录时间 |

## 2. UserSession (用户会话)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | String(36) | UUID主键 |
| user_id | String(36) | 用户ID外键 |
| session_token | String(500) | 会话令牌 |
| refresh_token | String(500) | 刷新令牌 |
| ip_address | String(45) | IP地址 |
| user_agent | String(500) | 用户代理 |
| device_info | JSON | 设备信息 |
| is_active | Boolean | 是否活跃 |
| expires_at | DateTime | 过期时间 |
| created_at | DateTime | 创建时间 |
| last_activity_at | DateTime | 最后活动时间 |

## 3. Conversation (对话)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | String(36) | UUID主键 |
| user_id | String(36) | 用户ID外键 |
| title | String(255) | 标题 |
| description | Text | 描述 |
| is_archived | Boolean | 是否归档 |
| is_starred | Boolean | 是否加星 |
| metadata | JSON | 元数据 |
| created_at | DateTime | 创建时间 |
| updated_at | DateTime | 更新时间 |

## 4. Message (消息)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | String(36) | UUID主键 |
| conversation_id | String(36) | 对话ID外键 |
| role | Enum | 角色：user/assistant/system |
| content | Text | 消息内容 |
| tokens_used | Integer | 使用Token数 |
| metadata | JSON | 元数据 |
| created_at | DateTime | 创建时间 |

## 5. Document (文档)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | String(36) | UUID主键 |
| user_id | String(36) | 用户ID外键 |
| filename | String(255) | 存储文件名 |
| original_filename | String(255) | 原始文件名 |
| file_path | String(500) | 文件路径 |
| file_size | Integer | 文件大小(字节) |
| file_type | Enum | 类型：pdf/docx/xlsx/xls/csv/txt |
| mime_type | String(100) | MIME类型 |
| status | Enum | 状态：pending/processing/completed/failed |
| extracted_text | Text | 提取的文本 |
| structured_data | JSON | 结构化数据 |
| analysis_result | JSON | 分析结果 |
| metadata | JSON | 元数据 |
| error_message | Text | 错误信息 |
| created_at | DateTime | 创建时间 |
| processed_at | DateTime | 处理完成时间 |

## 6. ConversationDocument (对话-文档关联)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | String(36) | UUID主键 |
| conversation_id | String(36) | 对话ID外键 |
| document_id | String(36) | 文档ID外键 |
| added_at | DateTime | 添加时间 |

## 7. AnalysisTemplate (分析模板)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | String(36) | UUID主键 |
| name | String(255) | 模板名称 |
| description | Text | 描述 |
| template_content | Text | 模板内容 |
| category | String(100) | 分类 |
| is_public | Boolean | 是否公开 |
| created_by | String(36) | 创建者ID |
| created_at | DateTime | 创建时间 |
| updated_at | DateTime | 更新时间 |

## 实体关系图

```
User ──┬──< UserSession
       ├──< Conversation ──< Message
       │                    └──< ConversationDocument
       └──< Document ────────┘
```
