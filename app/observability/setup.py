from fastapi import FastAPI
from app.observability.prometheus import metrics_router
from app.observability.middleware import ObservabilityMiddleware, AgentObservability
from app.agent.audit import AuditLogger, StdoutAuditHandler
from app.agent.metrics import MetricsCollector


def setup_observability(app: FastAPI):
    app.add_middleware(ObservabilityMiddleware)
    
    app.include_router(metrics_router, tags=["Observability"])
    
    audit_logger = AuditLogger.get_instance()
    audit_logger.add_handler(StdoutAuditHandler())
    
    MetricsCollector.get_instance()
    
    return app


observability = AgentObservability()
