from __future__ import annotations

import os
from functools import lru_cache

from app.repositories.transactional import TransactionalInMemorySheetsRepository


@lru_cache
def get_runtime_repository() -> TransactionalInMemorySheetsRepository | None:
    """Compose the credential-free store only in local/test mode.

    Production stays fail-closed until the credentialed Google adapter is
    explicitly composed; the local store never receives production secrets.
    """
    mode = os.getenv("VADHIYAR_RUNTIME_MODE", "unavailable").lower()
    return TransactionalInMemorySheetsRepository() if mode in {"local", "test"} else None
