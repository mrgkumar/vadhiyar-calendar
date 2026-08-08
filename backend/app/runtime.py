from __future__ import annotations

import os
import logging
from functools import lru_cache
from typing import Any

from app.config import Settings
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
        return TransactionalInMemorySheetsRepository()
    if mode != "google":
        return None
    try:
        return compose_google_repository(Settings())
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
