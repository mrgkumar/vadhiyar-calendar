from datetime import UTC, datetime


def readiness_payload() -> dict[str, object]:
    return {"status": "ready", "environment": "local", "checkedAt": datetime.now(UTC).isoformat()}
