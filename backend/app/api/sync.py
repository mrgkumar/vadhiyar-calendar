from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from app.auth.dependencies import current_session
from app.auth.models import AuthenticatedSession
from app.services.sync import AuthorizedSyncService, BootstrapDataset, DeltaPage, SyncIntegrationUnavailable, UnavailableSyncService

router = APIRouter(tags=["sync"])


def get_sync_service() -> AuthorizedSyncService | UnavailableSyncService:
    # Deliberately fail closed. Production wiring must provide a Google Sheets
    # repository through dependency injection; this is not a memory-backed app store.
    return UnavailableSyncService()


@router.get("/bootstrap", response_model=BootstrapDataset)
def bootstrap(
    session: AuthenticatedSession = Depends(current_session),
    service: AuthorizedSyncService | UnavailableSyncService = Depends(get_sync_service),
) -> BootstrapDataset:
    try:
        return service.bootstrap(session.user)
    except SyncIntegrationUnavailable as error:
        raise HTTPException(status_code=503, detail="SYNC_UNAVAILABLE") from error


@router.get("/sync", response_model=DeltaPage)
def sync(
    cursor: int = Query(ge=0),
    limit: int = Query(default=200, ge=1, le=500),
    session: AuthenticatedSession = Depends(current_session),
    service: AuthorizedSyncService | UnavailableSyncService = Depends(get_sync_service),
) -> DeltaPage:
    try:
        return service.delta(session.user, cursor, limit=limit)
    except SyncIntegrationUnavailable as error:
        raise HTTPException(status_code=503, detail="SYNC_UNAVAILABLE") from error
