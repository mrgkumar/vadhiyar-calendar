from datetime import UTC, datetime
from typing import Any


def readiness_payload(*, environment: str = "local", runtime_available: bool = False) -> dict[str, Any]:
    """Build a cheap readiness response without making provider API calls."""
    production_runtime_ready = environment != "production" or runtime_available
    external_status = "deferred" if environment != "production" else ("available" if runtime_available else "unavailable")
    return {
        "status": "ready" if production_runtime_ready else "not_ready",
        "environment": environment,
        "checks": {
            "authoritativeRepository": "available" if runtime_available else "unavailable",
            "externalDependencies": external_status,
        },
        "checkedAt": datetime.now(UTC).isoformat(),
    }
