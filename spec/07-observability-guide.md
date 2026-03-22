# DeepResearch Agent 观测体系使用指南

## 概述

本观测体系面向三类用户群体，提供不同层次的监控和分析能力。

---

## 👥 用户角色与视角

| 角色 | 关注重点 | 访问方式 |
|------|---------|---------|
| **市场部门负责人** | 业务价值、效率、成本 | Grafana 业务面板 |
| **IT 部门** | 系统稳定性、性能 | Grafana 系统面板 + Prometheus |
| **Agent 开发者** | 调试、排错、优化 | 追踪链 + 详细日志 |

---

## 📊 1. 市场部门负责人视角

### 核心关注指标

| 指标名称 | 说明 | 目标值 |
|---------|------|--------|
| `dr_analysis_requests_total` | 分析请求总数 | 持续增长 |
| `dr_analysis_duration_seconds` | 单次分析耗时 | < 60秒 |
| `dr_documents_uploaded_total` | 上传文档数 | - |
| `dr_active_users` | 活跃用户数 | 峰值利用率 |
| `dr_analysis_cost_estimate` | 每次分析成本 | 降低单次成本 |
| `dr_conversations_total` | 对话总数（按部门） | 市场部使用率 |

### 典型问题与解答

**Q: 市场部一个月做了多少次分析？**
```promql
sum(increase(dr_analysis_requests_total{status="success"}[30d]))
```

**Q: 平均每次分析需要多长时间？**
```promql
histogram_quantile(0.5, rate(dr_analysis_duration_seconds_bucket[7d]))
```

**Q: 分析服务成本是多少？**
```promql
dr_analysis_cost_estimate
```

**Q: 市场部 vs 其他部门的使用对比？**
```promql
sum by (user_department) (dr_conversations_total)
```

### Grafana 业务面板建议

```
┌─────────────────────────────────────────────────────────────┐
│                    业务概览                                  │
├──────────────┬──────────────┬──────────────┬────────────────┤
│ 本月分析次数  │  节省人工时间  │  当前成本    │   活跃用户数    │
│    1,234     │   123 小时    │  ¥2,345     │     45         │
├──────────────┴──────────────┴──────────────┴────────────────┤
│                                                             │
│  分析趋势图 (近30天)                                          │
│  ▁▂▃▅▆▇█▇▆▅▄▃▂▃▄▅▆▇▆▅▃                                       │
│                                                             │
├─────────────────────────────────────────────────────────────┤
│  部门使用分布          │   分析类型分布                       │
│  ████████████ 65%    │   ████████ 45% 票房分析             │
│  ██████ 25%          │   ██████ 30% 观众分析                │
│  ███ 10%             │   ████ 25% 营销建议                  │
└─────────────────────────────────────────────────────────────┘
```

---

## 🖥️ 2. IT 部门视角

### 核心关注指标

| 指标名称 | 说明 | 告警阈值 |
|---------|------|---------|
| `dr_http_requests_total` | HTTP 请求量 | - |
| `dr_http_request_duration_seconds` | HTTP 延迟 P99 | > 2s |
| `dr_database_connections_active` | 数据库连接 | > 80 |
| `dr_database_query_duration_seconds` | 数据库查询时间 | > 1s |
| `dr_redis_connections_active` | Redis 连接 | - |
| `dr_active_sessions` | 活跃会话数 | - |
| `dr_system_cpu_usage_percent` | CPU 使用率 | > 80% |
| `dr_system_memory_usage_bytes` | 内存使用 | > 85% |
| `dr_uptime_seconds` | 服务运行时间 | - |

### 典型问题与解答

**Q: 系统当前健康状态？**
```promql
# HTTP 成功率
sum(rate(dr_http_requests_total{status_code=~"2.."}[5m])) / sum(rate(dr_http_requests_total[5m])) * 100

# API P99 延迟
histogram_quantile(0.99, rate(dr_http_request_duration_seconds_bucket[5m]))
```

**Q: 数据库连接是否正常？**
```promql
dr_database_connections_active
dr_database_query_duration_seconds{query_type="select"}
```

**Q: 是否需要扩容？**
```promql
# CPU 趋势
dr_system_cpu_usage_percent

# 活跃会话趋势
dr_active_sessions
```

**Q: 服务是否稳定（可用性）？**
```promql
dr_uptime_seconds / 86400  # 转换为天数
```

### Grafana 系统面板建议

```
┌─────────────────────────────────────────────────────────────┐
│                    系统健康状态                              │
├──────────────┬──────────────┬──────────────┬────────────────┤
│   CPU 使用    │   内存使用    │  数据库连接  │   服务可用性    │
│    45% ✅    │    62% ✅    │    23       │   99.9% ✅     │
├──────────────┴──────────────┴──────────────┴────────────────┤
│                                                             │
│  API 延迟趋势 (P50/P95/P99)                                  │
│  ──────────────────────────────────                         │
│  P50 ▓▓▓▓▓▓▓▓▓▓▓▓░░░░ 120ms                                 │
│  P95 ▓▓▓▓▓▓▓▓▓▓░░░░░░░ 450ms                                │
│  P99 ▓▓▓▓▓▓▓▓▓▓▓░░░░░░ 890ms                                │
│                                                             │
├─────────────────────────────────────────────────────────────┤
│  HTTP 状态码分布        │   端点响应时间 Top5                  │
│  200 ████████ 92%      │   /api/analyze    890ms            │
│  400 █ 2%              │   /api/documents  234ms            │
│  500 ░░ <1%            │   /api/chat       123ms            │
└─────────────────────────────────────────────────────────────┘
```

### 告警规则建议

```yaml
groups:
  - name: deepresearch-alerts
    rules:
      - alert: HighHttpLatency
        expr: histogram_quantile(0.99, rate(dr_http_request_duration_seconds_bucket[5m])) > 2
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "HTTP P99 延迟过高"
          
      - alert: HighErrorRate
        expr: sum(rate(dr_http_requests_total{status_code=~"5.."}[5m])) / sum(rate(dr_http_requests_total[5m])) > 0.01
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "错误率超过 1%"
          
      - alert: HighCpuUsage
        expr: dr_system_cpu_usage_percent > 80
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "CPU 使用率超过 80%"
```

---

## 🔧 3. Agent 开发者视角

### 核心关注指标

| 指标名称 | 说明 | 用途 |
|---------|------|------|
| `dr_llm_calls_total` | LLM 调用次数 | 成本统计 |
| `dr_llm_latency_seconds` | LLM 响应延迟 | 性能优化 |
| `dr_llm_token_usage` | Token 消耗 | Token 预算 |
| `dr_llm_errors_total` | LLM 错误数 | 错误分析 |
| `dr_tool_calls_total` | 工具调用次数 | 工具使用分析 |
| `dr_tool_latency_seconds` | 工具执行时间 | 工具性能 |
| `dr_trace_spans_total` | 追踪跨度 | 链路分析 |
| `dr_agent_decisions_total` | Agent 决策次数 | 决策分析 |

### 追踪数据使用

追踪数据包含完整的执行链路，用于调试和性能分析：

```python
# 获取特定 trace 的完整链路
trace_id = "abc123"
trace = observability.get_trace(trace_id)

# 输出示例
[
  {
    "span_id": "span_001",
    "name": "analysis.full",
    "start_time": "2024-01-15T10:00:00",
    "duration_ms": 5234,
    "attributes": {
      "user_id": "user_123",
      "document_length": 15000
    }
  },
  {
    "span_id": "span_002",
    "parent_span_id": "span_001",
    "name": "llm.call",
    "duration_ms": 3200,
    "attributes": {
      "model": "gpt-4-turbo-preview",
      "prompt_tokens": 2500,
      "completion_tokens": 800
    }
  }
]
```

### 典型调试场景

**场景 1: LLM 调用失败**

```python
# 查看错误日志
AUDIT: {"event_type": "llm.call.error", "trace_id": "abc123", "data": {"error": "rate_limit_exceeded"}}

# 查看对应追踪
observability.get_trace("abc123")
```

**场景 2: 分析结果不符合预期**

```python
# 查找相关追踪
trace = observability.get_trace(trace_id)

# 分析链路
for span in trace:
    print(f"{span['name']}: {span['duration_ms']}ms")
    if span.get('attributes'):
        print(f"  输入长度: {span['attributes'].get('document_length')}")
        print(f"  Token 消耗: {span['attributes'].get('llm.total_tokens')}")
```

**场景 3: 性能优化**

```promql
# 找出最慢的 LLM 调用
topk(10,
  histogram_quantile(0.99, rate(dr_llm_latency_seconds_bucket[1h]))
)

# 分析 Token 消耗趋势
sum by (model) (increase(dr_llm_token_usage_total[24h]))

# 工具调用性能分析
histogram_quantile(0.95, rate(dr_tool_latency_seconds_bucket[1h]))
```

### Grafana 开发者面板建议

```
┌─────────────────────────────────────────────────────────────┐
│                    LLM 性能分析                              │
├──────────────┬──────────────┬──────────────┬────────────────┤
│  今日 LLM 调用 │   Token 消耗  │  平均延迟    │   错误率       │
│     1,234    │   2.5M      │   1.2s      │   0.5%        │
├──────────────┴──────────────┴──────────────┴────────────────┤
│                                                             │
│  Token 消耗趋势                                              │
│  ▁▂▃▄▅▆▇█▇▆▅▄▃▂▁▂▃▄▅▆▇▆▅▃▂▁                               │
│                                                             │
├─────────────────────────────────────────────────────────────┤
│  模型使用分布          │   工具调用分布                       │
│  GPT-4     ███ 65%   │   document_parser  ██████ 45%      │
│  GPT-3.5   ██ 35%    │   data_extractor    ████ 30%        │
│                     │   report_generator   ██ 25%         │
├─────────────────────────────────────────────────────────────┤
│  最近错误追踪                                                  │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ trace_id    │ error_type        │ time              │   │
│  │ abc123      │ rate_limit        │ 10:23:45         │   │
│  │ def456      │ invalid_request   │ 09:12:33         │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

---

## 📐 架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                    DeepResearch 观测体系                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐            │
│  │   Tracing   │  │   Metrics   │  │    Audit    │            │
│  │   (追踪)    │  │   (指标)    │  │   (日志)    │            │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘            │
│         │                 │                 │                    │
│         ▼                 ▼                 ▼                    │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐            │
│  │   Zipkin    │  │ Prometheus  │  │   ELK       │            │
│  │   /Jaeger   │  │             │  │   /文件     │            │
│  └─────────────┘  └──────┬──────┘  └─────────────┘            │
│                           │                                     │
│                           ▼                                     │
│                   ┌─────────────┐                             │
│                   │   Grafana   │                             │
│                   └─────────────┘                             │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│  暴露端点                                                    │
│  GET /metrics     → Prometheus 抓取                           │
│  GET /trace/{id}  → 开发者查看追踪链                          │
│  Header: X-Trace-ID → 自动注入请求追踪 ID                      │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│  指标命名规范: dr_{category}_{name}                             │
│  category: analysis | http | llm | tool | database | system   │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🔌 快速集成

### 1. 查看追踪

```bash
# 获取指定 trace 的完整链路
curl http://localhost:8000/trace/{trace_id}
```

### 2. Prometheus 查询示例

```bash
# 获取所有指标
curl http://localhost:8000/metrics

# Prometheus 配置示例
scrape_configs:
  - job_name: 'deepresearch'
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/metrics'
```

### 3. 开发者调试

```python
from app.observability.setup import observability

# 在代码中获取追踪
trace = observability.get_trace(trace_id)

# 手动记录自定义指标
MetricsCollector.record_analysis_request("market_report", 5.2, True)
MetricsCollector.record_llm_call("gpt-4", 1.2, {"prompt": 1000, "completion": 500}, True)
```
