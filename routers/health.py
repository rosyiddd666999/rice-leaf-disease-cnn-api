import asyncio

from fastapi import APIRouter, HTTPException, Response

from core.logging import get_logger
from core.metrics import METRICS_CONTENT_TYPE, metrics_payload
from models import HealthResponse
from services.ai_engine import is_model_loaded
from services.database import ping

logger = get_logger(__name__)
router = APIRouter(tags=["health"])


@router.get("/", include_in_schema=False)
async def root():
    return {"message": "PadiCare AI BFF is Running"}


@router.get("/health", response_model=HealthResponse)
async def health():
    return {"status": "ok"}


@router.get("/ready", response_model=HealthResponse)
async def ready():
    checks = {"model": is_model_loaded(), "database": False}

    try:
        await asyncio.to_thread(ping)
        checks["database"] = True
    except Exception:
        logger.warning("Readiness check database gagal", exc_info=True)

    if all(checks.values()):
        return {"status": "ready", "checks": checks}

    raise HTTPException(
        status_code=503,
        detail={"status": "not_ready", "checks": checks},
    )


@router.get("/metrics", include_in_schema=False)
async def metrics():
    return Response(content=metrics_payload(), media_type=METRICS_CONTENT_TYPE)
