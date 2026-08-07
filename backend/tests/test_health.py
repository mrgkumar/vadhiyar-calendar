import pytest
from fastapi import HTTPException

from app.api.health import live, ready
from app.main import app
from app.runtime import get_runtime_repository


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
    get_runtime_repository.cache_clear()


def test_security_headers_middleware_is_installed() -> None:
    middleware_names = {getattr(middleware.cls, "__name__", "") for middleware in app.user_middleware}
    assert "BaseHTTPMiddleware" in middleware_names
