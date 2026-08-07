from __future__ import annotations

import os
from functools import lru_cache
from typing import Any

from app.config import Settings
from app.repositories.google_transactional import GoogleSheetsTransactionalRepository
from app.repositories.transactional import TransactionalInMemorySheetsRepository


@lru_cache
def get_runtime_repository() -> TransactionalInMemorySheetsRepository | None:
    """Compose the credential-free store only in local/test mode.

    Production stays fail-closed until the credentialed Google adapter is
    explicitly composed; the local store never receives production secrets.
    """
    mode = os.getenv("VADHIYAR_RUNTIME_MODE", "unavailable").lower()
    return TransactionalInMemorySheetsRepository() if mode in {"local", "test"} else None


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
