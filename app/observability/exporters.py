import httpx
from typing import Dict, List, Optional
from app.config import settings


class TracingExporter:
    def __init__(self, endpoint: str = None):
        self.endpoint = endpoint or "http://localhost:6831/zipkin"
        self.enabled = bool(endpoint)
    
    async def export(self, spans: List[Dict]):
        if not self.enabled or not spans:
            return
        
        traces = self._convert_to_zipkin(spans)
        
        async with httpx.AsyncClient() as client:
            try:
                await client.post(
                    self.endpoint,
                    json=traces,
                    timeout=5.0
                )
            except Exception as e:
                print(f"Failed to export traces: {e}")
    
    def _convert_to_zipkin(self, spans: List[Dict]) -> List[Dict]:
        zipkin_spans = []
        
        for span in spans:
            zipkin_span = {
                "id": span.get("span_id", ""),
                "parentId": span.get("parent_span_id"),
                "traceId": span.get("trace_id", ""),
                "name": span.get("name", ""),
                "timestamp": self._datetime_to_microseconds(span.get("start_time")),
                "duration": int(span.get("duration_ms", 0) * 1000),
                "localEndpoint": {
                    "serviceName": "deepresearch-agent",
                    "ipv4": "127.0.0.1"
                },
                "tags": span.get("attributes", {}),
                "annotations": [
                    {
                        "timestamp": self._datetime_to_microseconds(evt.get("timestamp")),
                        "value": evt.get("name", "")
                    }
                    for evt in span.get("events", [])
                ]
            }
            zipkin_spans.append(zipkin_span)
        
        return zipkin_spans
    
    def _datetime_to_microseconds(self, dt_str: str) -> int:
        from datetime import datetime
        if not dt_str:
            return 0
        try:
            dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
            return int(dt.timestamp() * 1000000)
        except:
            return 0


class JaegerExporter:
    def __init__(self, agent_host: str = "localhost", agent_port: int = 6831):
        self.agent_host = agent_host
        self.agent_port = agent_port
        self.enabled = True
    
    async def export(self, spans: List[Dict]):
        if not self.enabled or not spans:
            return
        
        import struct
        import socket
        
        for span in spans:
            try:
                jaeger_span = self._convert_to_jaeger(span)
                self._send_span(jaeger_span)
            except Exception as e:
                print(f"Failed to export span: {e}")
    
    def _convert_to_jaeger(self, span: Dict) -> Dict:
        return {
            "traceIdHigh": 0,
            "traceIdLow": int(span.get("trace_id", "0")[:16], 16) if span.get("trace_id") else 0,
            "spanId": int(span.get("span_id", "0")[:16], 16) if span.get("span_id") else 0,
            "parentSpanId": int(span.get("parent_span_id", "0")[:16], 16) if span.get("parent_span_id") else 0,
            "operationName": span.get("name", ""),
            "flags": 1,
            "startTime": int(span.get("duration_ms", 0) * 1000),
            "duration": int(span.get("duration_ms", 0) * 1000),
            "tags": [
                {"key": k, "vStr": str(v)}
                for k, v in (span.get("attributes", {})).items()
            ],
            "logs": [
                {"timestamp": 0, "fields": [{"key": e.get("name", ""), "vStr": str(e.get("attributes", {}))}]}
                for e in span.get("events", [])
            ]
        }
    
    def _send_span(self, span: Dict):
        pass


def create_trace_exporter(exporter_type: str = "zipkin", **kwargs) -> TracingExporter:
    if exporter_type == "zipkin":
        return TracingExporter(endpoint=kwargs.get("endpoint"))
    elif exporter_type == "jaeger":
        return JaegerExporter(
            agent_host=kwargs.get("host", "localhost"),
            agent_port=kwargs.get("port", 6831)
        )
    else:
        return TracingExporter()
