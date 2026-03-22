from prometheus_client import Counter, Histogram, Gauge, Info, CollectorRegistry, generate_latest
from typing import Dict, Optional
import time


class MetricsCollector:
    _instance: Optional['MetricsCollector'] = None
    _initialized: bool = False
    
    def __init__(self, registry: CollectorRegistry = None):
        self.registry = registry or CollectorRegistry()
        self._init_metrics()
    
    @classmethod
    def get_instance(cls) -> 'MetricsCollector':
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
    
    def _init_metrics(self):
        if MetricsCollector._initialized:
            return
        
        self._init_business_metrics()
        self._init_system_metrics()
        self._init_developer_metrics()
        
        MetricsCollector._initialized = True
    
    def _init_business_metrics(self):
        self.analysis_requests_total = Counter(
            'dr_analysis_requests_total',
            'Total analysis requests from marketing department',
            ['analysis_type', 'status'],
            registry=self.registry
        )
        
        self.analysis_duration_seconds = Histogram(
            'dr_analysis_duration_seconds',
            'Analysis request duration for marketing',
            ['analysis_type'],
            buckets=[5.0, 10.0, 30.0, 60.0, 120.0, 300.0, 600.0],
            registry=self.registry
        )
        
        self.documents_uploaded_total = Counter(
            'dr_documents_uploaded_total',
            'Total documents uploaded',
            ['document_type', 'source'],
            registry=self.registry
        )
        
        self.document_processing_duration_seconds = Histogram(
            'dr_document_processing_duration_seconds',
            'Document processing time',
            ['document_type'],
            buckets=[1.0, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0],
            registry=self.registry
        )
        
        self.active_users_gauge = Gauge(
            'dr_active_users',
            'Number of active users in current period',
            ['period'],
            registry=self.registry
        )
        
        self.analysis_cost_estimate = Gauge(
            'dr_analysis_cost_estimate',
            'Estimated cost per analysis in USD',
            registry=self.registry
        )
        
        self.analysis_results_total = Counter(
            'dr_analysis_results_total',
            'Total analysis results generated',
            ['analysis_type'],
            registry=self.registry
        )
        
        self.conversations_total = Counter(
            'dr_conversations_total',
            'Total conversations created',
            ['user_department'],
            registry=self.registry
        )
        
        self.messages_total = Counter(
            'dr_messages_total',
            'Total messages in conversations',
            ['message_type'],
            registry=self.registry
        )
    
    def _init_system_metrics(self):
        self.http_requests_total = Counter(
            'dr_http_requests_total',
            'Total HTTP requests',
            ['method', 'endpoint', 'status_code'],
            registry=self.registry
        )
        
        self.http_request_duration_seconds = Histogram(
            'dr_http_request_duration_seconds',
            'HTTP request duration',
            ['method', 'endpoint'],
            buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.0, 5.0],
            registry=self.registry
        )
        
        self.database_connections_active = Gauge(
            'dr_database_connections_active',
            'Active database connections',
            registry=self.registry
        )
        
        self.database_query_duration_seconds = Histogram(
            'dr_database_query_duration_seconds',
            'Database query duration',
            ['query_type'],
            buckets=[0.001, 0.01, 0.05, 0.1, 0.5, 1.0],
            registry=self.registry
        )
        
        self.redis_connections_active = Gauge(
            'dr_redis_connections_active',
            'Active Redis connections',
            registry=self.registry
        )
        
        self.active_sessions = Gauge(
            'dr_active_sessions',
            'Number of active user sessions',
            registry=self.registry
        )
        
        self.active_conversations = Gauge(
            'dr_active_conversations',
            'Number of active conversations',
            registry=self.registry
        )
        
        self.system_cpu_usage = Gauge(
            'dr_system_cpu_usage_percent',
            'System CPU usage percentage',
            registry=self.registry
        )
        
        self.system_memory_usage = Gauge(
            'dr_system_memory_usage_bytes',
            'System memory usage in bytes',
            registry=self.registry
        )
        
        self.uptime_seconds = Gauge(
            'dr_uptime_seconds',
            'Application uptime in seconds',
            registry=self.registry
        )
    
    def _init_developer_metrics(self):
        self.llm_calls_total = Counter(
            'dr_llm_calls_total',
            'Total LLM API calls',
            ['model', 'status'],
            registry=self.registry
        )
        
        self.llm_token_usage = Counter(
            'dr_llm_tokens_used_total',
            'Total tokens used',
            ['model', 'token_type'],
            registry=self.registry
        )
        
        self.llm_latency_seconds = Histogram(
            'dr_llm_latency_seconds',
            'LLM API latency in seconds',
            ['model'],
            buckets=[0.5, 1.0, 2.0, 5.0, 10.0, 30.0, 60.0],
            registry=self.registry
        )
        
        self.llm_errors_total = Counter(
            'dr_llm_errors_total',
            'Total LLM errors',
            ['model', 'error_type'],
            registry=self.registry
        )
        
        self.tool_calls_total = Counter(
            'dr_tool_calls_total',
            'Total tool/function calls',
            ['tool_name', 'status'],
            registry=self.registry
        )
        
        self.tool_latency_seconds = Histogram(
            'dr_tool_latency_seconds',
            'Tool call latency',
            ['tool_name'],
            buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 5.0],
            registry=self.registry
        )
        
        self.trace_spans_total = Counter(
            'dr_trace_spans_total',
            'Total trace spans created',
            ['span_type', 'status'],
            registry=self.registry
        )
        
        self.agent_decisions_total = Counter(
            'dr_agent_decisions_total',
            'Total agent decisions',
            ['decision_type'],
            registry=self.registry
        )
        
        self.prompt_tokens_per_request = Histogram(
            'dr_prompt_tokens_per_request',
            'Prompt tokens per request',
            ['model'],
            buckets=[100, 500, 1000, 2000, 5000, 10000, 20000],
            registry=self.registry
        )
        
        self.completion_tokens_per_request = Histogram(
            'dr_completion_tokens_per_request',
            'Completion tokens per request',
            ['model'],
            buckets=[50, 100, 200, 500, 1000, 2000, 4000],
            registry=self.registry
        )
    
    @staticmethod
    def record_analysis_request(analysis_type: str, duration: float, success: bool):
        collector = MetricsCollector.get_instance()
        status = "success" if success else "error"
        collector.analysis_requests_total.labels(analysis_type=analysis_type, status=status).inc()
        collector.analysis_duration_seconds.labels(analysis_type=analysis_type).observe(duration)
    
    @staticmethod
    def record_document_upload(doc_type: str, source: str = "manual"):
        collector = MetricsCollector.get_instance()
        collector.documents_uploaded_total.labels(document_type=doc_type, source=source).inc()
    
    @staticmethod
    def record_document_processing(doc_type: str, duration: float, success: bool):
        collector = MetricsCollector.get_instance()
        status = "success" if success else "error"
        collector.documents_uploaded_total.labels(document_type=doc_type, source="processed")
        collector.document_processing_duration_seconds.labels(document_type=doc_type).observe(duration)
    
    @staticmethod
    def record_conversation(user_department: str = "unknown"):
        collector = MetricsCollector.get_instance()
        collector.conversations_total.labels(user_department=user_department).inc()
    
    @staticmethod
    def record_message(message_type: str = "user"):
        collector = MetricsCollector.get_instance()
        collector.messages_total.labels(message_type=message_type).inc()
    
    @staticmethod
    def set_active_users(count: int, period: str = "5min"):
        collector = MetricsCollector.get_instance()
        collector.active_users_gauge.labels(period=period).set(count)
    
    @staticmethod
    def set_analysis_cost(cost_usd: float):
        collector = MetricsCollector.get_instance()
        collector.analysis_cost_estimate.set(cost_usd)
    
    @staticmethod
    def record_http_request(method: str, endpoint: str, status_code: int, duration: float):
        collector = MetricsCollector.get_instance()
        collector.http_requests_total.labels(
            method=method,
            endpoint=endpoint,
            status_code=str(status_code)
        ).inc()
        collector.http_request_duration_seconds.labels(method=method, endpoint=endpoint).observe(duration)
    
    @staticmethod
    def record_database_query(query_type: str, duration: float):
        collector = MetricsCollector.get_instance()
        collector.database_query_duration_seconds.labels(query_type=query_type).observe(duration)
    
    @staticmethod
    def set_database_connections(count: int):
        collector = MetricsCollector.get_instance()
        collector.database_connections_active.set(count)
    
    @staticmethod
    def set_redis_connections(count: int):
        collector = MetricsCollector.get_instance()
        collector.redis_connections_active.set(count)
    
    @staticmethod
    def set_active_sessions(count: int):
        collector = MetricsCollector.get_instance()
        collector.active_sessions.set(count)
    
    @staticmethod
    def set_active_conversations(count: int):
        collector = MetricsCollector.get_instance()
        collector.active_conversations.set(count)
    
    @staticmethod
    def record_llm_call(model: str, latency: float, tokens: Dict[str, int], success: bool, error_type: str = None):
        collector = MetricsCollector.get_instance()
        status = "success" if success else "error"
        
        collector.llm_calls_total.labels(model=model, status=status).inc()
        collector.llm_latency_seconds.labels(model=model).observe(latency)
        
        if "prompt" in tokens:
            collector.llm_token_usage.labels(model=model, token_type="prompt").inc(tokens["prompt"])
            collector.prompt_tokens_per_request.labels(model=model).observe(tokens["prompt"])
        if "completion" in tokens:
            collector.llm_token_usage.labels(model=model, token_type="completion").inc(tokens["completion"])
            collector.completion_tokens_per_request.labels(model=model).observe(tokens["completion"])
        if "total" in tokens:
            collector.llm_token_usage.labels(model=model, token_type="total").inc(tokens["total"])
        
        if not success and error_type:
            collector.llm_errors_total.labels(model=model, error_type=error_type).inc()
    
    @staticmethod
    def record_tool_call(tool_name: str, duration: float, success: bool):
        collector = MetricsCollector.get_instance()
        status = "success" if success else "error"
        collector.tool_calls_total.labels(tool_name=tool_name, status=status).inc()
        collector.tool_latency_seconds.labels(tool_name=tool_name).observe(duration)
    
    @staticmethod
    def record_trace_span(span_type: str, status: str = "success"):
        collector = MetricsCollector.get_instance()
        collector.trace_spans_total.labels(span_type=span_type, status=status).inc()
    
    @staticmethod
    def record_agent_decision(decision_type: str):
        collector = MetricsCollector.get_instance()
        collector.agent_decisions_total.labels(decision_type=decision_type).inc()
    
    @staticmethod
    def set_system_metrics(cpu_percent: float, memory_bytes: int):
        collector = MetricsCollector.get_instance()
        collector.system_cpu_usage.set(cpu_percent)
        collector.system_memory_usage.set(memory_bytes)
    
    @staticmethod
    def set_uptime(seconds: float):
        collector = MetricsCollector.get_instance()
        collector.uptime_seconds.set(seconds)
    
    @staticmethod
    def generate_metrics() -> bytes:
        collector = MetricsCollector.get_instance()
        return generate_latest(collector.registry)


class Timer:
    def __init__(self):
        self.start_time = time.perf_counter()
        self.end_time: Optional[float] = None
    
    def stop(self) -> float:
        self.end_time = time.perf_counter()
        return self.elapsed()
    
    def elapsed(self) -> float:
        if self.end_time:
            return self.end_time - self.start_time
        return time.perf_counter() - self.start_time
    
    def elapsed_ms(self) -> float:
        return self.elapsed() * 1000


from typing import Optional
