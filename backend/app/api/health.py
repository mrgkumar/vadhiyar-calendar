from fastapi import APIRouter

from app.services.health import readiness_payload

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live")
def live() -> dict[str, str]:
    return {"status": "alive"}


@router.get("/ready")
def ready() -> dict[str, object]:
    # Dependency checks are intentionally deferred; this endpoint is cheap and local.
    return readiness_payload()
