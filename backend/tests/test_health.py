import asyncio
import json

import pytest
from fastapi import HTTPException
from fastapi import Response
from starlette.requests import Request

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


def test_cors_is_exact_origin_credentialed_and_not_wildcard() -> None:
    cors = next(middleware for middleware in app.user_middleware if getattr(middleware.cls, "__name__", "") == "CORSMiddleware")
    assert cors.kwargs["allow_origins"] == ["http://localhost:5173"]
    assert cors.kwargs["allow_credentials"] is True
    assert "*" not in cors.kwargs["allow_origins"]
    assert set(cors.kwargs["allow_headers"]) == {"Accept", "Content-Type", "Idempotency-Key", "If-Match-Version", "X-CSRF-Token", "X-Request-ID"}


def test_api_security_middleware_disables_http_caching() -> None:
    response = asyncio.run(_security_response())
    assert response.headers["cache-control"] == "no-store"


def test_hsts_is_not_emitted_by_local_http_server(monkeypatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "local")
    response = asyncio.run(_security_response())
    assert response.status_code == 200
    assert "strict-transport-security" not in response.headers


def test_hsts_is_emitted_in_production(monkeypatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "production")
    response = asyncio.run(_security_response())
    assert response.status_code == 200
    assert response.headers["strict-transport-security"] == "max-age=31536000; includeSubDomains"


async def _security_response() -> Response:
    scope = {"type": "http", "method": "GET", "path": "/api/v1/health/live", "headers": [], "query_string": b"", "scheme": "http", "server": ("testserver", 80), "client": ("testclient", 1234), "root_path": ""}
    request = Request(scope)

    async def call_next(_request: Request) -> Response:
        return Response(content="ok", media_type="text/plain")

    from app.main import security_headers

    return await security_headers(request, call_next)


def test_workbook_drift_is_a_structured_retryable_error_not_a_version_conflict() -> None:
    handler = app.exception_handlers[GoogleWorkbookDriftError]
    response = asyncio.run(handler(None, GoogleWorkbookDriftError("fictional drift")))
    assert response.status_code == 503
    assert response.headers["retry-after"] == "0"
    assert json.loads(response.body) == {"detail": "AUTHORITATIVE_WORKBOOK_DRIFT", "message": "fictional drift"}
