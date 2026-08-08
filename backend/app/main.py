import logging
import os
import time
from fastapi import Request
from fastapi.responses import JSONResponse
from uuid import uuid4
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.api.auth import router as auth_router
from app.api.clients import router as clients_router
from app.api.colleagues import router as colleagues_router
from app.api.event_types import router as event_types_router
from app.api.users import router as users_router
from app.api.events import router as events_router
from app.api.assignments import router as assignments_router
from app.api.tasks import router as tasks_router
from app.api.conflicts import router as conflicts_router
from app.api.intake import router as intake_router
from app.api.outreach import router as outreach_router
from app.api.series import router as series_router
from app.api.calendar import router as calendar_router
from app.api.health import router as health_router
from app.api.sync import router as sync_router
from app.logging_config import configure_logging
from app.repositories.google_transactional import GoogleWorkbookDriftError

configure_logging()


@asynccontextmanager
async def lifespan(_: FastAPI):
    logging.getLogger("vadhiyar.api").info("application_started")
    yield


app = FastAPI(title="Vadhiyar Calendar API", version="0.1.0", lifespan=lifespan)
settings = get_settings()

# The browser is hosted separately (GitHub Pages) from the API (Cloud Run).
# Use one configured origin and credentials rather than a wildcard, because
# application sessions are HttpOnly cookies and mutations use CSRF headers.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.app_origin],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Accept", "Content-Type", "Idempotency-Key", "If-Match-Version", "X-CSRF-Token", "X-Request-ID"],
    expose_headers=["X-Request-ID"],
)


@app.exception_handler(GoogleWorkbookDriftError)
async def workbook_drift_handler(_: Request, error: GoogleWorkbookDriftError) -> JSONResponse:
    """Return an explicit retryable response without mislabeling drift as a version conflict."""
    return JSONResponse(
        status_code=503,
        content={"detail": "AUTHORITATIVE_WORKBOOK_DRIFT", "message": str(error)},
        headers={"Retry-After": "0"},
    )


@app.middleware("http")
async def security_headers(request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid4())
    started = time.perf_counter()
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    response.headers.setdefault("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'; base-uri 'none'")
    response.headers.setdefault("Cache-Control", "no-store")
    # HSTS is deliberately production-only. Emitting it from the local HTTP
    # server can cause a browser to rewrite future localhost requests to HTTPS.
    if os.getenv("ENVIRONMENT", "local").lower() == "production":
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    response.headers["X-Request-ID"] = request_id
    logging.getLogger("vadhiyar.http").info("http_request", extra={
        "request_id": request_id, "method": request.method, "path": request.url.path,
        "status_code": response.status_code, "duration_ms": round((time.perf_counter() - started) * 1000, 2),
    })
    return response


app.include_router(health_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(clients_router, prefix="/api/v1")
app.include_router(colleagues_router, prefix="/api/v1")
app.include_router(event_types_router, prefix="/api/v1")
app.include_router(users_router, prefix="/api/v1")
app.include_router(events_router, prefix="/api/v1")
app.include_router(assignments_router, prefix="/api/v1")
app.include_router(tasks_router, prefix="/api/v1")
app.include_router(conflicts_router, prefix="/api/v1")
app.include_router(intake_router, prefix="/api/v1")
app.include_router(outreach_router, prefix="/api/v1")
app.include_router(series_router, prefix="/api/v1")
app.include_router(calendar_router, prefix="/api/v1")
app.include_router(sync_router, prefix="/api/v1")
