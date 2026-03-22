from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
from app.agent.audit import AuditLogger, AuditEventType, StdoutAuditHandler
from app.agent.metrics import MetricsCollector
from app.agent.observability import AgentTracer, AgentContext, uuid4_short
import time


class ObservabilityMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp):
        super().__init__(app)
        self.audit_logger = AuditLogger.get_instance()
        self.audit_logger.add_handler(StdoutAuditHandler())
        self.tracer = AgentTracer.get_instance()
        self.metrics = MetricsCollector.get_instance()
    
    async def dispatch(self, request: Request, call_next):
        trace_id = request.headers.get("X-Trace-ID", uuid4_short())
        request.state.trace_id = trace_id
        
        user_id = await self._get_user_id(request)
        
        context = self.tracer.create_context(trace_id)
        span = self.tracer.start_span(
            f"http.{request.method}",
            trace_id=trace_id,
            context=context
        )
        span.add_attribute("http.method", request.method)
        span.add_attribute("http.url", str(request.url))
        span.add_attribute("http.path", request.url.path)
        
        start_time = time.perf_counter()
        
        try:
            response = await call_next(request)
            duration = time.perf_counter() - start_time
            
            span.add_attribute("http.status_code", response.status_code)
            span.add_attribute("http.duration_ms", duration * 1000)
            
            status = "success" if response.status_code < 400 else "error"
            self.metrics.record_agent_request(
                request_type=f"http_{request.method}",
                duration=duration,
                success=status == "success"
            )
            
            self.audit_logger.log_event(
                event_type=AuditEventType.API_REQUEST,
                user_id=user_id or "anonymous",
                trace_id=trace_id,
                span_id=span.span_id,
                data={
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "duration_ms": duration * 1000
                }
            )
            
            self.tracer.end_span(span, status)
            self.tracer.remove_context(trace_id)
            
            response.headers["X-Trace-ID"] = trace_id
            return response
            
        except Exception as e:
            duration = time.perf_counter() - start_time
            span.add_attribute("error", str(e))
            span.add_attribute("http.duration_ms", duration * 1000)
            
            self.tracer.end_span(span, "error", str(e))
            self.tracer.remove_context(trace_id)
            
            self.audit_logger.log_event(
                event_type=AuditEventType.API_ERROR,
                user_id=user_id or "anonymous",
                trace_id=trace_id,
                span_id=span.span_id,
                data={
                    "method": request.method,
                    "path": request.url.path,
                    "error": str(e),
                    "duration_ms": duration * 1000
                }
            )
            raise
    
    async def _get_user_id(self, request: Request) -> str:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
            from app.core.security import decode_token
            payload = decode_token(token)
            if payload:
                return payload.get("sub", "unknown")
        return "anonymous"


class AgentObservability:
    def __init__(self):
        self.tracer = AgentTracer.get_instance()
        self.audit_logger = AuditLogger.get_instance()
        self.metrics = MetricsCollector.get_instance()
    
    def start_trace(self, operation_name: str, user_id: str, 
                   conversation_id: str = None) -> AgentContext:
        trace_id = uuid4_short()
        context = self.tracer.create_context(trace_id)
        
        self.tracer.start_span(operation_name, trace_id=trace_id, context=context)
        
        return context
    
    def end_trace(self, context: AgentContext, status: str = "success",
                 error_message: str = None):
        for span in context.spans:
            if span.status == "ongoing":
                self.tracer.end_span(span, status, error_message)
        
        self.tracer.remove_context(context.trace_id)
    
    def record_llm(self, context: AgentContext, model: str,
                  latency: float, tokens: dict, success: bool,
                  user_message: str = "", response: str = ""):
        if success:
            self.tracer.record_llm_call(
                trace_id=context.trace_id,
                model=model,
                prompt_tokens=tokens.get("prompt", 0),
                completion_tokens=tokens.get("completion", 0),
                latency_ms=latency * 1000,
                response_id=uuid4_short(),
                user_message=user_message,
                assistant_response=response,
                context=context
            )
            
            self.metrics.record_llm_call(
                model=model,
                latency=latency,
                tokens=tokens,
                success=True
            )
        else:
            self.tracer.record_llm_error(
                trace_id=context.trace_id,
                model=model,
                error=response,
                latency_ms=latency * 1000,
                context=context
            )
            
            self.metrics.record_llm_call(
                model=model,
                latency=latency,
                tokens={"prompt": 0, "completion": 0},
                success=False
            )
    
    def record_document(self, context: AgentContext, document_id: str,
                       document_type: str, duration: float,
                       content_length: int, success: bool, error: str = None):
        self.tracer.record_document_processing(
            trace_id=context.trace_id,
            document_id=document_id,
            document_type=document_type,
            processing_time_ms=duration * 1000,
            extracted_content_length=content_length,
            success=success,
            error=error,
            context=context
        )
        
        self.metrics.record_document_processing(
            doc_type=document_type,
            duration=duration,
            success=success
        )
    
    def get_trace(self, trace_id: str) -> list:
        return self.tracer.get_trace(trace_id)
