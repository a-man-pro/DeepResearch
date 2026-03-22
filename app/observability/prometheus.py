from fastapi import APIRouter, Response
from app.agent.metrics import MetricsCollector

metrics_router = APIRouter()


@metrics_router.get("/metrics")
async def metrics():
    return Response(
        content=MetricsCollector.generate_metrics(),
        media_type="text/plain"
    )
