from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Path, status
from pydantic import BaseModel, ConfigDict, Field

from app.auth.dependencies import require_admin_session, require_csrf
from app.auth.models import AuthenticatedSession
from app.repositories.transactional import IdempotencyConflict, RepositoryVersionConflict
from app.services.intake import (IntakeImportResult, IntakeNotFoundError, IntakeReviewResult, IntakeService,
                                 IntakeServiceUnavailable, IntakeValidationError, UnavailableIntakeService)
from app.runtime import get_runtime_repository

router = APIRouter(prefix="/intake-requests", tags=["intake"])


class IntakeImportInput(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    source_id: str = Field(alias="sourceId", min_length=1)
    apply: bool = False
    records: list[dict[str, object]] = Field(default_factory=list)


class IntakeReviewInput(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    action: str
    mapped_fields: dict[str, object] = Field(default_factory=dict, alias="mappedFields")


def get_intake_service() -> IntakeService | UnavailableIntakeService:
    repo = get_runtime_repository()
    return IntakeService(repo) if repo else UnavailableIntakeService()


@router.get("", operation_id="listIntakeRequests", response_model=list[dict[str, object]])
def list_intake(session: AuthenticatedSession = Depends(require_admin_session), service=Depends(get_intake_service)):
    try: return service.list(session.user)
    except PermissionError as error: raise HTTPException(status_code=403, detail="FORBIDDEN") from error
    except IntakeServiceUnavailable as error: raise HTTPException(status_code=503, detail="INTAKE_SERVICE_UNAVAILABLE") from error


@router.get("/{intake_request_id}", operation_id="getIntakeRequest", response_model=dict[str, object])
def get_intake(intake_request_id: Annotated[UUID, Path(alias="intakeRequestId")], session: AuthenticatedSession = Depends(require_admin_session), service=Depends(get_intake_service)):
    try:
        result = service.get(session.user, intake_request_id)
    except PermissionError as error:
        raise HTTPException(status_code=403, detail="FORBIDDEN") from error
    except IntakeServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="INTAKE_SERVICE_UNAVAILABLE") from error
    if result is None: raise HTTPException(status_code=404, detail="NOT_FOUND")
    return result


@router.post("/import", operation_id="importIntakeRequests", response_model=IntakeImportResult)
def import_intake(payload: IntakeImportInput, idempotency_key: UUID = Header(alias="Idempotency-Key"),
                  session: AuthenticatedSession = Depends(require_admin_session), _csrf: str = Depends(require_csrf), service=Depends(get_intake_service)):
    try: return service.import_records(session.user, payload.source_id, payload.records, apply=payload.apply, request_id=idempotency_key)
    except PermissionError as error: raise HTTPException(status_code=403, detail="FORBIDDEN") from error
    except IntakeServiceUnavailable as error: raise HTTPException(status_code=503, detail="INTAKE_SERVICE_UNAVAILABLE") from error
    except IntakeValidationError as error: raise HTTPException(status_code=422, detail=str(error)) from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error: raise HTTPException(status_code=409, detail="MUTATION_CONFLICT") from error


@router.post("/{intake_request_id}/review", operation_id="reviewIntakeRequest", response_model=IntakeReviewResult)
def review_intake(intake_request_id: Annotated[UUID, Path(alias="intakeRequestId")], payload: IntakeReviewInput, idempotency_key: UUID = Header(alias="Idempotency-Key"),
                  expected_version: int = Header(alias="If-Match-Version", ge=1), session: AuthenticatedSession = Depends(require_admin_session),
                  _csrf: str = Depends(require_csrf), service=Depends(get_intake_service)):
    try:
        return service.review(session.user, intake_request_id, payload.action, payload.mapped_fields,
                              expected_version=expected_version, request_id=idempotency_key)
    except PermissionError as error:
        raise HTTPException(status_code=403, detail="FORBIDDEN") from error
    except IntakeServiceUnavailable as error: raise HTTPException(status_code=503, detail="INTAKE_SERVICE_UNAVAILABLE") from error
    except IntakeNotFoundError as error: raise HTTPException(status_code=404, detail="NOT_FOUND") from error
    except IntakeValidationError as error: raise HTTPException(status_code=422, detail=str(error)) from error
    except RepositoryVersionConflict as error: raise HTTPException(status_code=409, detail="VERSION_CONFLICT") from error
    except IdempotencyConflict as error: raise HTTPException(status_code=409, detail="MUTATION_CONFLICT") from error
