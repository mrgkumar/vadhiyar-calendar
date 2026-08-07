from datetime import UTC, datetime
from typing import Any


def readiness_payload(*, environment: str = "local", runtime_available: bool = False) -> dict[str, Any]:
    """Build a cheap readiness response without making provider API calls."""
    production_runtime_ready = environment != "production" or runtime_available
    return {
        "status": "ready" if production_runtime_ready else "not_ready",
        "environment": environment,
        "checks": {
            "authoritativeRepository": "available" if runtime_available else "unavailable",
            "externalDependencies": "deferred" if environment != "production" else "configured",
        },
        "checkedAt": datetime.now(UTC).isoformat(),
    }
