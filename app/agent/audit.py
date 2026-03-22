import json
from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum
import uuid


class AuditEventType(Enum):
    AGENT_START = "agent.start"
    AGENT_END = "agent.end"
    AGENT_ERROR = "agent.error"
    LLM_CALL_START = "llm.call.start"
    LLM_CALL_END = "llm.call.end"
    LLM_CALL_ERROR = "llm.call.error"
    TOOL_CALL_START = "tool.call.start"
    TOOL_CALL_END = "tool.call.end"
    TOOL_CALL_ERROR = "tool.call.error"
    USER_MESSAGE = "user.message"
    ASSISTANT_MESSAGE = "assistant.message"
    DOCUMENT_UPLOAD = "document.upload"
    DOCUMENT_PROCESS_START = "document.process.start"
    DOCUMENT_PROCESS_END = "document.process.end"
    DOCUMENT_PROCESS_ERROR = "document.process.error"
    ANALYSIS_START = "analysis.start"
    ANALYSIS_END = "analysis.end"
    ANALYSIS_ERROR = "analysis.error"
    SESSION_CREATE = "session.create"
    SESSION_EXPIRE = "session.expire"
    SESSION_REVOKE = "session.revoke"
    USER_LOGIN = "user.login"
    USER_LOGOUT = "user.logout"
    USER_LOGIN_FAILED = "user.login.failed"
    API_REQUEST = "api.request"
    API_ERROR = "api.error"


class AuditEvent:
    def __init__(
        self,
        event_type: AuditEventType,
        user_id: str,
        conversation_id: Optional[str] = None,
        trace_id: Optional[str] = None,
        span_id: Optional[str] = None,
        data: Optional[Dict[str, Any]] = None
    ):
        self.timestamp = datetime.utcnow()
        self.event_type = event_type
        self.user_id = user_id
        self.conversation_id = conversation_id
        self.trace_id = trace_id or uuid.uuid4().hex[:16]
        self.span_id = span_id
        self.data = data or {}
        self.id = uuid.uuid4().hex[:16]
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "event_type": self.event_type.value,
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "user_id": self.user_id,
            "conversation_id": self.conversation_id,
            "data": self.data
        }
    
    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False)
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'AuditEvent':
        event = cls(
            event_type=AuditEventType(data["event_type"]),
            user_id=data["user_id"],
            conversation_id=data.get("conversation_id"),
            trace_id=data.get("trace_id"),
            span_id=data.get("span_id"),
            data=data.get("data", {})
        )
        event.id = data.get("id", event.id)
        event.timestamp = datetime.fromisoformat(data["timestamp"])
        return event


class AuditLogger:
    _instance: Optional['AuditLogger'] = None
    
    def __init__(self):
        self._handlers: List['AuditHandler'] = []
        self._buffer: List[AuditEvent] = []
        self._buffer_size = 100
        self._flush_interval = 5
    
    @classmethod
    def get_instance(cls) -> 'AuditLogger':
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
    
    def add_handler(self, handler: 'AuditHandler'):
        self._handlers.append(handler)
    
    def log(self, event: AuditEvent):
        self._buffer.append(event)
        
        for handler in self._handlers:
            try:
                handler.handle(event)
            except Exception as e:
                print(f"Audit handler error: {e}")
        
        if len(self._buffer) >= self._buffer_size:
            self.flush()
    
    def flush(self):
        for event in self._buffer:
            for handler in self._handlers:
                try:
                    handler.flush([event])
                except Exception as e:
                    print(f"Audit flush error: {e}")
        self._buffer.clear()
    
    def log_event(
        self,
        event_type: AuditEventType,
        user_id: str,
        conversation_id: Optional[str] = None,
        trace_id: Optional[str] = None,
        span_id: Optional[str] = None,
        data: Optional[Dict] = None
    ):
        event = AuditEvent(
            event_type=event_type,
            user_id=user_id,
            conversation_id=conversation_id,
            trace_id=trace_id,
            span_id=span_id,
            data=data
        )
        self.log(event)
        return event
    
    def log_agent_start(self, user_id: str, conversation_id: str, 
                        request_data: Dict, trace_id: str):
        return self.log_event(
            event_type=AuditEventType.AGENT_START,
            user_id=user_id,
            conversation_id=conversation_id,
            trace_id=trace_id,
            data={"request": request_data}
        )
    
    def log_agent_end(self, user_id: str, conversation_id: str,
                     result_summary: Dict, trace_id: str):
        return self.log_event(
            event_type=AuditEventType.AGENT_END,
            user_id=user_id,
            conversation_id=conversation_id,
            trace_id=trace_id,
            data={"result": result_summary}
        )
    
    def log_llm_call(self, user_id: str, conversation_id: str,
                    model: str, latency_ms: float,
                    prompt_tokens: int, completion_tokens: int,
                    trace_id: str, span_id: str, success: bool,
                    error: str = None):
        return self.log_event(
            event_type=AuditEventType.LLM_CALL_END if success else AuditEventType.LLM_CALL_ERROR,
            user_id=user_id,
            conversation_id=conversation_id,
            trace_id=trace_id,
            span_id=span_id,
            data={
                "model": model,
                "latency_ms": latency_ms,
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "success": success,
                "error": error
            }
        )
    
    def log_tool_call(self, user_id: str, conversation_id: str,
                      tool_name: str, tool_input: Dict,
                      trace_id: str, span_id: str, success: bool,
                      result_summary: str = None, error: str = None):
        return self.log_event(
            event_type=AuditEventType.TOOL_CALL_END if success else AuditEventType.TOOL_CALL_ERROR,
            user_id=user_id,
            conversation_id=conversation_id,
            trace_id=trace_id,
            span_id=span_id,
            data={
                "tool_name": tool_name,
                "input": tool_input,
                "success": success,
                "result_summary": result_summary,
                "error": error
            }
        )
    
    def log_document_process(self, user_id: str, document_id: str,
                            document_type: str, file_name: str,
                            file_size: int, trace_id: str, success: bool,
                            processing_time_ms: float = None,
                            content_length: int = None, error: str = None):
        return self.log_event(
            event_type=AuditEventType.DOCUMENT_PROCESS_END if success else AuditEventType.DOCUMENT_PROCESS_ERROR,
            user_id=user_id,
            conversation_id=None,
            trace_id=trace_id,
            data={
                "document_id": document_id,
                "document_type": document_type,
                "file_name": file_name,
                "file_size": file_size,
                "success": success,
                "processing_time_ms": processing_time_ms,
                "content_length": content_length,
                "error": error
            }
        )
    
    def log_user_login(self, user_id: str, username: str,
                      ip_address: str, user_agent: str, success: bool,
                      error: str = None):
        return self.log_event(
            event_type=AuditEventType.USER_LOGIN if success else AuditEventType.USER_LOGIN_FAILED,
            user_id=user_id,
            data={
                "username": username,
                "ip_address": ip_address,
                "user_agent": user_agent,
                "success": success,
                "error": error
            }
        )
    
    def log_session_create(self, user_id: str, session_id: str,
                          ip_address: str):
        return self.log_event(
            event_type=AuditEventType.SESSION_CREATE,
            user_id=user_id,
            data={
                "session_id": session_id,
                "ip_address": ip_address
            }
        )


class AuditHandler(ABC):
    @abstractmethod
    def handle(self, event: AuditEvent):
        pass
    
    def flush(self, events: List[AuditEvent]):
        pass


class ConsoleAuditHandler(AuditHandler):
    def handle(self, event: AuditEvent):
        print(f"AUDIT [{event.timestamp.isoformat()}] {event.event_type.value}: {event.to_json()}", flush=True)


class FileAuditHandler(AuditHandler):
    def __init__(self, filepath: str):
        self.filepath = filepath
        self._file = None
    
    def handle(self, event: AuditEvent):
        try:
            with open(self.filepath, 'a', encoding='utf-8') as f:
                f.write(event.to_json() + '\n')
        except Exception as e:
            print(f"Failed to write audit log: {e}")


class StdoutAuditHandler(AuditHandler):
    def handle(self, event: AuditEvent):
        import sys
        sys.stdout.write(f"AUDIT: {event.to_json()}\n")
        sys.stdout.flush()


from abc import ABC, abstractmethod
