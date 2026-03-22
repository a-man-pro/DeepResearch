from typing import Dict, List, Optional, Any, Callable
from abc import ABC, abstractmethod
from datetime import datetime
import uuid
import time
import json


class AgentSpan:
    def __init__(self, name: str, parent_span_id: Optional[str] = None):
        self.span_id = uuid4_short()
        self.parent_span_id = parent_span_id
        self.trace_id: Optional[str] = None
        self.name = name
        self.start_time = datetime.utcnow()
        self.end_time: Optional[datetime] = None
        self.attributes: Dict[str, Any] = {}
        self.events: List[Dict] = []
        self.status = "ongoing"
        self.error_message: Optional[str] = None
    
    def add_attribute(self, key: str, value: Any):
        if value is not None:
            self.attributes[key] = value
    
    def add_event(self, name: str, attributes: Dict = None):
        self.events.append({
            "name": name,
            "timestamp": datetime.utcnow().isoformat(),
            "attributes": attributes or {}
        })
    
    def set_status(self, status: str, error_message: str = None):
        self.status = status
        if error_message:
            self.error_message = error_message
            self.add_attribute("error.message", error_message)
    
    def finish(self, status: str = "success", error_message: str = None):
        self.end_time = datetime.utcnow()
        if status != "success" and error_message:
            self.set_status(status, error_message)
        else:
            self.status = status
    
    @property
    def duration_ms(self) -> float:
        if self.end_time:
            return (self.end_time - self.start_time).total_seconds() * 1000
        return -1
    
    def to_dict(self) -> Dict:
        return {
            "span_id": self.span_id,
            "parent_span_id": self.parent_span_id,
            "trace_id": self.trace_id,
            "name": self.name,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration_ms": self.duration_ms,
            "attributes": self.attributes,
            "events": self.events,
            "status": self.status,
            "error_message": self.error_message
        }


def uuid4_short() -> str:
    return uuid.uuid4().hex[:16]


class AgentContext:
    def __init__(self):
        self.trace_id: str = uuid4_short()
        self.spans: List[AgentSpan] = []
        self._current_span: Optional[AgentSpan] = None
        self._span_stack: List[AgentSpan] = []
    
    @property
    def current_span(self) -> Optional[AgentSpan]:
        return self._current_span
    
    def start_span(self, name: str) -> AgentSpan:
        parent_id = None
        if self._current_span:
            parent_id = self._current_span.span_id
        
        span = AgentSpan(name, parent_span_id=parent_id)
        span.trace_id = self.trace_id
        self.spans.append(span)
        self._span_stack.append(span)
        self._current_span = span
        return span
    
    def end_span(self, span: AgentSpan, status: str = "success", error_message: str = None):
        span.finish(status, error_message)
        if self._span_stack and self._span_stack[-1] == span:
            self._span_stack.pop()
        if self._span_stack:
            self._current_span = self._span_stack[-1]
        else:
            self._current_span = None
    
    def get_spans(self) -> List[Dict]:
        return [s.to_dict() for s in self.spans]


class AgentTracer:
    _instances: Dict[str, 'AgentTracer'] = {}
    
    def __init__(self, service_name: str = "deepresearch-agent"):
        self.service_name = service_name
        self.contexts: Dict[str, AgentContext] = {}
    
    @classmethod
    def get_instance(cls, service_name: str = "deepresearch-agent") -> 'AgentTracer':
        if service_name not in cls._instances:
            cls._instances[service_name] = cls(service_name)
        return cls._instances[service_name]
    
    def create_context(self, trace_id: str = None) -> AgentContext:
        ctx = AgentContext()
        if trace_id:
            ctx.trace_id = trace_id
        self.contexts[ctx.trace_id] = ctx
        return ctx
    
    def get_context(self, trace_id: str) -> Optional[AgentContext]:
        return self.contexts.get(trace_id)
    
    def remove_context(self, trace_id: str):
        if trace_id in self.contexts:
            del self.contexts[trace_id]
    
    def start_span(self, name: str, trace_id: str = None, context: AgentContext = None) -> AgentSpan:
        if context:
            return context.start_span(name)
        
        if trace_id:
            ctx = self.get_context(trace_id)
            if ctx:
                return ctx.start_span(name)
        
        trace_id = trace_id or uuid4_short()
        ctx = self.create_context(trace_id)
        return ctx.start_span(name)
    
    def end_span(self, span: AgentSpan, status: str = "success", error_message: str = None, context: AgentContext = None):
        if context:
            context.end_span(span, status, error_message)
            return
        for ctx in self.contexts.values():
            if span in ctx.spans:
                ctx.end_span(span, status, error_message)
                break
    
    def record_llm_call(
        self,
        trace_id: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        latency_ms: float,
        response_id: str,
        user_message: str,
        assistant_response: str,
        context: AgentContext = None
    ):
        span = self.start_span("llm.call", trace_id, context)
        span.add_attribute("llm.model", model)
        span.add_attribute("llm.prompt_tokens", prompt_tokens)
        span.add_attribute("llm.completion_tokens", completion_tokens)
        span.add_attribute("llm.total_tokens", prompt_tokens + completion_tokens)
        span.add_attribute("llm.latency_ms", latency_ms)
        span.add_attribute("llm.response_id", response_id)
        span.add_attribute("llm.user_message_length", len(user_message))
        span.add_attribute("llm.assistant_response_length", len(assistant_response))
        self.end_span(span, "success")
        return span
    
    def record_llm_error(
        self,
        trace_id: str,
        model: str,
        error: str,
        latency_ms: float,
        context: AgentContext = None
    ):
        span = self.start_span("llm.call", trace_id, context)
        span.add_attribute("llm.model", model)
        span.add_attribute("llm.latency_ms", latency_ms)
        span.add_attribute("error", error)
        self.end_span(span, "error", error)
        return span
    
    def record_tool_usage(
        self,
        trace_id: str,
        tool_name: str,
        tool_input: Dict,
        tool_output: Any,
        success: bool,
        latency_ms: float = None,
        context: AgentContext = None
    ):
        span = self.start_span(f"tool.{tool_name}", trace_id, context)
        span.add_attribute("tool.name", tool_name)
        span.add_attribute("tool.input_size", len(str(tool_input)))
        span.add_attribute("tool.success", success)
        if latency_ms is not None:
            span.add_attribute("tool.latency_ms", latency_ms)
        if success:
            span.add_attribute("tool.output_size", len(str(tool_output)))
        else:
            span.add_attribute("tool.error", str(tool_output))
        self.end_span(span, "success" if success else "error")
        return span
    
    def record_document_processing(
        self,
        trace_id: str,
        document_id: str,
        document_type: str,
        processing_time_ms: float,
        extracted_content_length: int,
        success: bool,
        error: str = None,
        context: AgentContext = None
    ):
        span = self.start_span("document.process", trace_id, context)
        span.add_attribute("document.id", document_id)
        span.add_attribute("document.type", document_type)
        span.add_attribute("document.processing_time_ms", processing_time_ms)
        span.add_attribute("document.content_length", extracted_content_length)
        span.add_attribute("document.success", success)
        if error:
            span.add_attribute("document.error", error)
        self.end_span(span, "success" if success else "error", error)
        return span
    
    def record_rag_retrieval(
        self,
        trace_id: str,
        query: str,
        documents_retrieved: int,
        relevant_chunks: int,
        context: AgentContext = None
    ):
        span = self.start_span("rag.retrieval", trace_id, context)
        span.add_attribute("rag.query_length", len(query))
        span.add_attribute("rag.documents_retrieved", documents_retrieved)
        span.add_attribute("rag.relevant_chunks", relevant_chunks)
        self.end_span(span, "success")
        return span
    
    def get_trace(self, trace_id: str) -> List[Dict]:
        ctx = self.get_context(trace_id)
        if ctx:
            return ctx.get_spans()
        return []


def trace_span(tracer: AgentTracer, span_name: str):
    def decorator(func):
        async def async_wrapper(*args, **kwargs):
            span = tracer.start_span(span_name)
            try:
                result = await func(*args, **kwargs)
                tracer.end_span(span, "success")
                return result
            except Exception as e:
                tracer.end_span(span, "error", str(e))
                raise
        
        def sync_wrapper(*args, **kwargs):
            span = tracer.start_span(span_name)
            try:
                result = func(*args, **kwargs)
                tracer.end_span(span, "success")
                return result
            except Exception as e:
                tracer.end_span(span, "error", str(e))
                raise
        
        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper
    return decorator
