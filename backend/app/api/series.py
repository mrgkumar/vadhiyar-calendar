from __future__ import annotations

from datetime import date, time
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Path, status
from pydantic import BaseModel, ConfigDict, Field

from app.auth.dependencies import require_admin_session, require_csrf
from app.auth.models import AuthenticatedSession
from app.config import Settings, get_settings
from app.models.enums import RecurrenceMode
from app.repositories.transactional import IdempotencyConflict, RepositoryVersionConflict
from app.services.clients import ClientNotFoundError
from app.services.events import EventNotFoundError
from app.services.series import (EventSeriesCreate, PanchangamImportResult, ReconciliationRequiredError, SeriesGenerationResult,
                                 SeriesMutationResult, SeriesNotFoundError, SeriesReconciliationPreview, SeriesReconciliationResult,
                                 PanchangamReconciliationPreview, SeriesService, SeriesServiceUnavailable, UnavailableSeriesService)
from app.services.panchangam import PanchangamCandidateRequest, PanchangamCandidateResult
from app.runtime import get_runtime_repository

router = APIRouter(tags=["recurrence"])


class PanchangamImportInput(BaseModel):
    apply: bool
    records: list[dict[str, object]] = Field(default_factory=list)


class EventSeriesInput(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    client_id: UUID = Field(alias="clientId")
    event_type_id: UUID | None = Field(default=None, alias="eventTypeId")
    title: str = Field(min_length=1)
    recurrence_mode: RecurrenceMode = Field(alias="recurrenceMode")
    recurrence_config: dict[str, object] = Field(default_factory=dict, alias="recurrenceConfig")
    start_date: date = Field(alias="startDate")
    end_date: date | None = Field(default=None, alias="endDate")
    default_start_time: time = Field(alias="defaultStartTime")
    default_duration_minutes: int = Field(default=60, alias="defaultDurationMinutes", ge=1)
    default_location: str | None = Field(default=None, alias="defaultLocation")
    default_maps_url: str | None = Field(default=None, alias="defaultMapsUrl")
    default_requirements: str | None = Field(default=None, alias="defaultRequirements")
    default_coverage_required: bool = Field(alias="defaultCoverageRequired")

    def to_domain(self) -> EventSeriesCreate:
        return EventSeriesCreate.model_validate(self.model_dump())


class SeriesReconciliationInput(BaseModel):
    patch: dict[str, object] = Field(default_factory=dict)


class SeriesReconciliationApprovalInput(SeriesReconciliationInput):
    preview_fingerprint: str = Field(alias="previewFingerprint", min_length=64, max_length=64)
    approved: bool = False
    model_config = ConfigDict(populate_by_name=True)


def get_series_service(settings: Settings = Depends(get_settings)) -> SeriesService | UnavailableSeriesService:
    repo = get_runtime_repository()
    return SeriesService(repo, settings.default_timezone) if repo else UnavailableSeriesService()


@router.get("/panchangam/dates", operation_id="listPanchangamDates", response_model=list[dict[str, object]])
def list_panchangam(session: AuthenticatedSession = Depends(require_admin_session), service=Depends(get_series_service)):
    try: return service.list_panchangam(session.user)
    except SeriesServiceUnavailable as error: raise HTTPException(status_code=503, detail="SERIES_SERVICE_UNAVAILABLE") from error


@router.post("/panchangam/import", operation_id="importPanchangamSource", response_model=PanchangamImportResult)
def import_panchangam(payload: PanchangamImportInput, idempotency_key: UUID = Header(alias="Idempotency-Key"), session: AuthenticatedSession = Depends(require_admin_session), _csrf: str = Depends(require_csrf), service=Depends(get_series_service)):
    try: return service.import_panchangam(session.user, payload.records, apply=payload.apply, request_id=idempotency_key)
    except SeriesServiceUnavailable as error: raise HTTPException(status_code=503, detail="SERIES_SERVICE_UNAVAILABLE") from error
    except ValueError as error: raise HTTPException(status_code=422, detail=str(error)) from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error: raise HTTPException(status_code=409, detail="MUTATION_CONFLICT") from error


@router.post("/panchangam/reconciliation-preview", operation_id="previewPanchangamReconciliation", response_model=PanchangamReconciliationPreview)
def preview_panchangam_reconciliation(payload: PanchangamImportInput, session: AuthenticatedSession = Depends(require_admin_session), service=Depends(get_series_service)):
    try: return service.preview_panchangam_reconciliation(session.user, payload.records)
    except SeriesServiceUnavailable as error: raise HTTPException(status_code=503, detail="SERIES_SERVICE_UNAVAILABLE") from error
    except ValueError as error: raise HTTPException(status_code=422, detail=str(error)) from error


@router.post("/panchangam/candidates", operation_id="findPanchangamCandidates", response_model=PanchangamCandidateResult)
def candidate_dates(payload: PanchangamCandidateRequest, session: AuthenticatedSession = Depends(require_admin_session), service=Depends(get_series_service)):
    try: return service.candidate_dates(session.user, payload)
    except SeriesServiceUnavailable as error: raise HTTPException(status_code=503, detail="SERIES_SERVICE_UNAVAILABLE") from error
    except ValueError as error: raise HTTPException(status_code=422, detail=str(error)) from error


@router.get("/event-series", operation_id="listEventSeries", response_model=list[dict[str, object]])
def list_series(session: AuthenticatedSession = Depends(require_admin_session), service=Depends(get_series_service)):
    try: return service.list_series(session.user)
    except SeriesServiceUnavailable as error: raise HTTPException(status_code=503, detail="SERIES_SERVICE_UNAVAILABLE") from error


@router.get("/event-series/{series_id}", operation_id="getEventSeries", response_model=dict[str, object])
def get_series(series_id: Annotated[UUID, Path(alias="seriesId")], session: AuthenticatedSession = Depends(require_admin_session), service=Depends(get_series_service)):
    try:
        result = service.get_series(session.user, series_id)
    except SeriesServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="SERIES_SERVICE_UNAVAILABLE") from error
    if result is None:
        raise HTTPException(status_code=404, detail="NOT_FOUND")
    return result


@router.post("/event-series", operation_id="createEventSeries", response_model=SeriesMutationResult, status_code=status.HTTP_201_CREATED)
def create_series(payload: EventSeriesInput, idempotency_key: UUID = Header(alias="Idempotency-Key"), session: AuthenticatedSession = Depends(require_admin_session), _csrf: str = Depends(require_csrf), service=Depends(get_series_service)):
    try: return service.create_series(session.user, payload.to_domain(), request_id=idempotency_key)
    except SeriesServiceUnavailable as error: raise HTTPException(status_code=503, detail="SERIES_SERVICE_UNAVAILABLE") from error
    except ClientNotFoundError as error: raise HTTPException(status_code=404, detail="CLIENT_NOT_FOUND") from error
    except EventNotFoundError as error: raise HTTPException(status_code=404, detail="EVENT_TYPE_NOT_FOUND") from error
    except ValueError as error: raise HTTPException(status_code=422, detail=str(error)) from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error: raise HTTPException(status_code=409, detail="MUTATION_CONFLICT") from error


@router.post("/event-series/{series_id}/generate", operation_id="generateSeriesOccurrences", response_model=SeriesGenerationResult)
def generate_series(series_id: Annotated[UUID, Path(alias="seriesId")], idempotency_key: UUID = Header(alias="Idempotency-Key"), session: AuthenticatedSession = Depends(require_admin_session), _csrf: str = Depends(require_csrf), service=Depends(get_series_service)):
    try: return service.generate(session.user, series_id, request_id=idempotency_key)
    except SeriesServiceUnavailable as error: raise HTTPException(status_code=503, detail="SERIES_SERVICE_UNAVAILABLE") from error
    except SeriesNotFoundError as error: raise HTTPException(status_code=404, detail="NOT_FOUND") from error
    except ValueError as error: raise HTTPException(status_code=422, detail=str(error)) from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error: raise HTTPException(status_code=409, detail="RECURRENCE_RECONCILIATION_REQUIRED") from error


@router.post("/event-series/{series_id}/reconciliation-preview", operation_id="previewEventSeriesReconciliation", response_model=SeriesReconciliationPreview)
def preview_series_reconciliation(series_id: Annotated[UUID, Path(alias="seriesId")], payload: SeriesReconciliationInput, session: AuthenticatedSession = Depends(require_admin_session), service=Depends(get_series_service)):
    try: return service.preview_reconciliation(series_id, payload.patch)
    except SeriesServiceUnavailable as error: raise HTTPException(status_code=503, detail="SERIES_SERVICE_UNAVAILABLE") from error
    except SeriesNotFoundError as error: raise HTTPException(status_code=404, detail="NOT_FOUND") from error
    except ValueError as error: raise HTTPException(status_code=422, detail=str(error)) from error


@router.post("/event-series/{series_id}/reconcile", operation_id="applyEventSeriesReconciliation", response_model=SeriesReconciliationResult)
def reconcile_series(series_id: Annotated[UUID, Path(alias="seriesId")], payload: SeriesReconciliationApprovalInput, expected_version: int = Header(alias="If-Match-Version", ge=1),
                     idempotency_key: UUID = Header(alias="Idempotency-Key"), session: AuthenticatedSession = Depends(require_admin_session),
                     _csrf: str = Depends(require_csrf), service=Depends(get_series_service)):
    try:
        return service.reconcile(session.user, series_id, payload.patch, expected_version=expected_version,
                                 preview_fingerprint=payload.preview_fingerprint, approved=payload.approved, request_id=idempotency_key)
    except SeriesServiceUnavailable as error: raise HTTPException(status_code=503, detail="SERIES_SERVICE_UNAVAILABLE") from error
    except SeriesNotFoundError as error: raise HTTPException(status_code=404, detail="NOT_FOUND") from error
    except ReconciliationRequiredError as error: raise HTTPException(status_code=409, detail="RECURRENCE_RECONCILIATION_REQUIRED") from error
    except ValueError as error: raise HTTPException(status_code=422, detail=str(error)) from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error: raise HTTPException(status_code=409, detail="MUTATION_CONFLICT") from error


@router.get("/event-series/{series_id}/health", operation_id="getSeriesHealth")
def series_health(series_id: Annotated[UUID, Path(alias="seriesId")], session: AuthenticatedSession = Depends(require_admin_session), service=Depends(get_series_service)):
    try: return service.health(series_id)
    except SeriesServiceUnavailable as error: raise HTTPException(status_code=503, detail="SERIES_SERVICE_UNAVAILABLE") from error
    except SeriesNotFoundError as error: raise HTTPException(status_code=404, detail="NOT_FOUND") from error
