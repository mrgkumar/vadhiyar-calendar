from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Path, status
from pydantic import BaseModel, ConfigDict, Field

from app.auth.dependencies import current_session, require_admin_session, require_csrf
from app.auth.models import AuthenticatedSession
from app.models.enums import OperationalConflictStatus
from app.repositories.transactional import IdempotencyConflict, RepositoryVersionConflict
from app.services.conflicts import ConflictMutationResult, ConflictNotFoundError, ConflictService, ConflictServiceUnavailable, UnavailableConflictService
from app.runtime import get_runtime_repository

router = APIRouter(prefix="/conflicts", tags=["conflicts"])


class ConflictPatch(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    conflict_status: OperationalConflictStatus = Field(alias="conflictStatus")


def get_conflict_service() -> ConflictService | UnavailableConflictService:
    repo = get_runtime_repository()
    return ConflictService(repo) if repo else UnavailableConflictService()


@router.get("", operation_id="listOperationalConflicts", response_model=list[dict[str, object]])
def list_conflicts(session: AuthenticatedSession = Depends(current_session), service=Depends(get_conflict_service)):
    try: return service.list(session.user)
    except ConflictServiceUnavailable as error: raise HTTPException(status_code=503, detail="CONFLICT_SERVICE_UNAVAILABLE") from error


@router.post("/recalculate", operation_id="recalculateOperationalConflicts")
def recalculate_conflicts(idempotency_key: UUID = Header(alias="Idempotency-Key"), session: AuthenticatedSession = Depends(require_admin_session),
                         _csrf: str = Depends(require_csrf), service=Depends(get_conflict_service)):
    try: return service.recalculate(session.user, request_id=idempotency_key)
    except PermissionError as error: raise HTTPException(status_code=403, detail="FORBIDDEN") from error
    except ConflictServiceUnavailable as error: raise HTTPException(status_code=503, detail="CONFLICT_SERVICE_UNAVAILABLE") from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error: raise HTTPException(status_code=409, detail="MUTATION_CONFLICT") from error


@router.patch("/{conflict_id}", operation_id="updateOperationalConflictState", response_model=ConflictMutationResult)
def update_conflict(conflict_id: Annotated[UUID, Path(alias="conflictId")], payload: ConflictPatch, idempotency_key: UUID = Header(alias="Idempotency-Key"),
                    expected_version: int = Header(alias="If-Match-Version", ge=1), session: AuthenticatedSession = Depends(require_admin_session),
                    _csrf: str = Depends(require_csrf), service=Depends(get_conflict_service)):
    try: return service.update_status(session.user, conflict_id, payload.conflict_status, expected_version=expected_version, request_id=idempotency_key)
    except PermissionError as error: raise HTTPException(status_code=403, detail="FORBIDDEN") from error
    except ConflictServiceUnavailable as error: raise HTTPException(status_code=503, detail="CONFLICT_SERVICE_UNAVAILABLE") from error
    except ConflictNotFoundError as error: raise HTTPException(status_code=404, detail="NOT_FOUND") from error
    except RepositoryVersionConflict as error: raise HTTPException(status_code=409, detail="VERSION_CONFLICT") from error
    except IdempotencyConflict as error: raise HTTPException(status_code=409, detail="MUTATION_CONFLICT") from error
