# 前端设计规范

## 设计理念
现代化、简洁、专业的企业级应用界面，采用浅色主题，强调信息层次和操作效率。

## 色彩系统

### 主色调
```css
--primary-color: #4f46e5;      /* 主要操作按钮、链接 */
--primary-hover: #4338ca;      /* 主色悬停态 */
--primary-light: #eef2ff;      /* 主色浅底 */
```

### 中性色
```css
--bg-color: #f8fafc;           /* 页面背景 */
--card-bg: #ffffff;            /* 卡片背景 */
--border-color: #e2e8f0;       /* 边框颜色 */
--text-primary: #0f172a;       /* 主要文字 */
--text-secondary: #64748b;     /* 次要文字 */
--text-muted: #94a3b8;         /* 弱化文字 */
```

### 功能色
```css
--success-color: #10b981;      /* 成功状态 */
--warning-color: #f59e0b;      /* 警告状态 */
--danger-color: #ef4444;       /* 错误/危险 */
--info-color: #3b82f6;         /* 信息提示 */
```

### 侧边栏
```css
--sidebar-bg: #1e293b;         /* 侧边栏背景 */
--sidebar-text: #f1f5f9;       /* 侧边栏文字 */
--sidebar-hover: rgba(255,255,255,0.1); /* 悬停态 */
```

## 字体规范

### 字体族
```css
font-family: 'Inter', -apple-system, BlinkMacSystemFont, 
             'Segoe UI', 'PingFang SC', 'Microsoft YaHei',
             sans-serif;
```

### 字号层级
| 用途 | 字号 | 字重 |
|------|------|------|
| 页面标题 | 24px / 1.5rem | 600 |
| 卡片标题 | 18px / 1.125rem | 600 |
| 正文 | 14px / 0.875rem | 400 |
| 辅助文字 | 12px / 0.75rem | 400 |
| 按钮文字 | 14px / 0.875rem | 500 |

### 行高
- 标题：1.3
- 正文：1.6
- 紧凑文本：1.4

## 间距系统

采用 4px 基准的间距系统：
```css
--spacing-xs: 4px;
--spacing-sm: 8px;
--spacing-md: 16px;
--spacing-lg: 24px;
--spacing-xl: 32px;
--spacing-2xl: 48px;
```

## 圆角规范
```css
--radius-sm: 4px;      /* 小元素：标签、小按钮 */
--radius-md: 8px;      /* 中等：输入框、按钮 */
--radius-lg: 12px;     /* 大元素：卡片 */
--radius-xl: 16px;     /* 超大：模态框 */
--radius-full: 9999px; /* 圆形：头像、徽章 */
```

## 阴影层级
```css
--shadow-sm: 0 1px 2px rgba(0,0,0,0.05);
--shadow-md: 0 4px 6px -1px rgba(0,0,0,0.1);
--shadow-lg: 0 10px 15px -3px rgba(0,0,0,0.1);
--shadow-xl: 0 20px 25px -5px rgba(0,0,0,0.1);
```

## 组件规范

### 按钮
- 主按钮：实心背景，白色文字
- 次按钮：白底边框，深色文字
- 文字按钮：无边框，主色文字
- 危险按钮：红色背景
- 最小高度：36px
- 内边距：8px 16px

### 输入框
- 高度：40px
- 边框：1px solid #e2e8f0
- 圆角：8px
- 聚焦态：主色边框 + 浅色阴影

### 卡片
- 背景：白色
- 圆角：12px
- 阴影：shadow-sm
- 内边距：16px - 24px

### 消息气泡
- 用户消息：主色背景，白色文字，右对齐
- AI消息：浅灰背景，深色文字，左对齐
- 最大宽度：80%
- 圆角：12px

## 响应式断点
```css
--breakpoint-sm: 640px;
--breakpoint-md: 768px;
--breakpoint-lg: 1024px;
--breakpoint-xl: 1280px;
```

## 动效规范
- 过渡时长：150ms (快速) / 200ms (标准) / 300ms (缓慢)
- 缓动函数：cubic-bezier(0.4, 0, 0.2, 1)
- 避免过度动画，保持界面响应迅速

## 图标使用
- 使用 Emoji 作为简单图标
- 保持风格统一
- 避免过度装饰
