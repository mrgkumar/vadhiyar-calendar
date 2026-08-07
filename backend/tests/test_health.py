from app.api.health import live, ready
from app.main import app


def test_live() -> None:
    assert live() == {"status": "alive"}
    assert "/api/v1/health/live" in app.openapi()["paths"]


def test_ready_is_cheap_local_response() -> None:
    assert ready()["status"] == "ready"
    assert "/api/v1/health/ready" in app.openapi()["paths"]


def test_security_headers_middleware_is_installed() -> None:
    middleware_names = {getattr(middleware.cls, "__name__", "") for middleware in app.user_middleware}
    assert "BaseHTTPMiddleware" in middleware_names
