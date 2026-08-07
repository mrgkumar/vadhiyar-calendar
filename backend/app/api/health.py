import os

from fastapi import APIRouter, HTTPException

from app.services.health import readiness_payload
from app.runtime import get_runtime_repository

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live", operation_id="healthLive")
def live() -> dict[str, str]:
    return {"status": "alive"}


@router.get("/ready", operation_id="healthReady", responses={503: {"description": "Production authoritative repository is unavailable"}})
def ready() -> dict[str, object]:
    environment = os.getenv("ENVIRONMENT", "local").lower()
    payload = readiness_payload(
        environment=environment,
        runtime_available=get_runtime_repository() is not None,
    )
    if payload["status"] != "ready":
        raise HTTPException(status_code=503, detail=payload)
    return payload
