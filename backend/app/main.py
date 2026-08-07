import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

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

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI):
    logging.getLogger("vadhiyar.api").info("application_started")
    yield


app = FastAPI(title="Vadhiyar Calendar API", version="0.1.0", lifespan=lifespan)


@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    response.headers.setdefault("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'; base-uri 'none'")
    response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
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
