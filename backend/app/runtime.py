from __future__ import annotations

import os
import logging
from functools import lru_cache
from typing import Any

from app.config import Settings
from app.calendar.google_provider import GoogleCalendarProvider
from app.calendar.processor import CalendarQueueProcessor
from app.repositories.google_transactional import GoogleSheetsTransactionalRepository
from app.repositories.transactional import TransactionalInMemorySheetsRepository

logger = logging.getLogger("vadhiyar.runtime")


@lru_cache
def get_runtime_repository() -> TransactionalInMemorySheetsRepository | GoogleSheetsTransactionalRepository | None:
    """Compose the explicitly selected authoritative repository.

    The local store is available only in local/test mode. ``google`` composes
    the backend-only Sheets adapter with ADC; any missing configuration or
    credential failure returns ``None`` so health and API dependencies fail
    closed instead of silently falling back to memory.
    """
    mode = os.getenv("VADHIYAR_RUNTIME_MODE", "unavailable").lower()
    if mode in {"local", "test"}:
        if os.getenv("ENVIRONMENT", "local").lower() == "production":
            logger.warning("in_memory_repository_forbidden_in_production")
            return None
        return TransactionalInMemorySheetsRepository()
    if mode != "google":
        return None
    try:
        settings = Settings()
        if not settings.google_mutations_enabled:
            logger.warning("google_repository_mutations_not_approved")
            return None
        return compose_google_repository(settings)
    except Exception as error:  # configuration, optional dependency, or ADC failure
        logger.warning("google_repository_unavailable", extra={"error_type": type(error).__name__})
        return None


def compose_google_repository(
    settings: Settings,
    *,
    sheets_service: Any | None = None,
) -> GoogleSheetsTransactionalRepository:
    """Build the explicit credentialed Sheets adapter without changing runtime mode.

    The service is injectable for contract/integration tests. When omitted, ADC
    is loaded by the Google client builder. Callers must deliberately compose
    this adapter; ``get_runtime_repository`` remains fail-closed until the
    production concurrency strategy is approved.
    """
    if sheets_service is None:
        from app.google_clients import build_sheets_service

        sheets_service = build_sheets_service()
    return GoogleSheetsTransactionalRepository(settings.operational_spreadsheet_id, sheets_service)


def compose_google_calendar_processor(
    settings: Settings,
    *,
    repository: GoogleSheetsTransactionalRepository | TransactionalInMemorySheetsRepository | None = None,
    calendar_service: Any | None = None,
) -> CalendarQueueProcessor:
    """Compose the backend Calendar worker with injectable provider seams.

    The processor only mutates authoritative queue/event state through the
    supplied repository after an outward Calendar result. No browser-facing
    Google client is involved.
    """
    if repository is None:
        repository = compose_google_repository(settings)
    if calendar_service is None:
        from app.google_clients import build_calendar_service

        calendar_service = build_calendar_service()
    return CalendarQueueProcessor(repository, GoogleCalendarProvider(calendar_service, settings.calendar_id))
