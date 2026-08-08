import asyncio
import json

import pytest
from fastapi import HTTPException

from app.api.health import live, ready
from app.main import app
from app.runtime import get_runtime_repository
from app.repositories.google_transactional import GoogleWorkbookDriftError


def test_live() -> None:
    assert live() == {"status": "alive"}
    assert "/api/v1/health/live" in app.openapi()["paths"]


def test_ready_is_cheap_local_response(monkeypatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "local")
    monkeypatch.delenv("VADHIYAR_RUNTIME_MODE", raising=False)
    get_runtime_repository.cache_clear()
    payload = ready()
    assert payload["status"] == "ready"
    assert payload["checks"]["externalDependencies"] == "deferred"
    assert "/api/v1/health/ready" in app.openapi()["paths"]


def test_production_ready_fails_without_authoritative_repository(monkeypatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.delenv("VADHIYAR_RUNTIME_MODE", raising=False)
    get_runtime_repository.cache_clear()
    with pytest.raises(HTTPException) as error:
        ready()
    assert error.value.status_code == 503
    assert error.value.detail["status"] == "not_ready"
    assert error.value.detail["checks"]["externalDependencies"] == "unavailable"
    get_runtime_repository.cache_clear()


def test_security_headers_middleware_is_installed() -> None:
    middleware_names = {getattr(middleware.cls, "__name__", "") for middleware in app.user_middleware}
    assert "BaseHTTPMiddleware" in middleware_names


def test_workbook_drift_is_a_structured_retryable_error_not_a_version_conflict() -> None:
    handler = app.exception_handlers[GoogleWorkbookDriftError]
    response = asyncio.run(handler(None, GoogleWorkbookDriftError("fictional drift")))
    assert response.status_code == 503
    assert response.headers["retry-after"] == "0"
    assert json.loads(response.body) == {"detail": "AUTHORITATIVE_WORKBOOK_DRIFT", "message": "fictional drift"}
