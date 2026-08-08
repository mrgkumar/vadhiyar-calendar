from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Path, status
from pydantic import BaseModel, ConfigDict, Field

from app.auth.dependencies import current_session, require_admin_session, require_csrf
from app.auth.models import AuthenticatedSession
from app.models.enums import AssignmentStatus
from app.repositories.transactional import IdempotencyConflict, RepositoryVersionConflict
from app.services.assignments import (AssignmentCreate, AssignmentDuplicateError, AssignmentMutationResult,
                                      AssignmentMutationValidationError, AssignmentNotFoundError, AssignmentService, AssignmentServiceUnavailable,
                                      UnavailableAssignmentService)
from app.runtime import get_runtime_repository

router = APIRouter(prefix="/assignments", tags=["assignments"])


class AssignmentInput(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    event_id: UUID = Field(alias="eventId")
    colleague_id: UUID = Field(alias="colleagueId")
    assigned_role: str = Field(alias="assignedRole", min_length=1)
    assignment_status: AssignmentStatus = Field(alias="assignmentStatus")
    assistant_note: str | None = Field(default=None, alias="assistantNote")

    def to_domain(self) -> AssignmentCreate:
        return AssignmentCreate.model_validate(self.model_dump())


class AssignmentPatch(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    assigned_role: str | None = Field(default=None, alias="assignedRole", min_length=1)
    assignment_status: AssignmentStatus | None = Field(default=None, alias="assignmentStatus")
    assistant_note: str | None = Field(default=None, alias="assistantNote")

    def to_patch(self) -> dict[str, object]:
        names = {"assigned_role": "AssignedRole", "assignment_status": "AssignmentStatus", "assistant_note": "AssistantNote"}
        return {names[key]: (value.value if hasattr(value, "value") else value)
                for key, value in self.model_dump(exclude_unset=True).items()}


def get_assignment_service() -> AssignmentService | UnavailableAssignmentService:
    repo = get_runtime_repository()
    return AssignmentService(repo) if repo else UnavailableAssignmentService()


@router.get("", operation_id="listAssignments", response_model=list[dict[str, object]])
def list_assignments(session: AuthenticatedSession = Depends(current_session),
                     service: AssignmentService | UnavailableAssignmentService = Depends(get_assignment_service)):
    try:
        return service.list(session.user)
    except AssignmentServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="ASSIGNMENT_SERVICE_UNAVAILABLE") from error


@router.post("", operation_id="createAssignment", response_model=AssignmentMutationResult, status_code=status.HTTP_201_CREATED)
def create_assignment(payload: AssignmentInput, idempotency_key: UUID = Header(alias="Idempotency-Key"),
                      session: AuthenticatedSession = Depends(require_admin_session), _csrf: str = Depends(require_csrf),
                      service: AssignmentService | UnavailableAssignmentService = Depends(get_assignment_service)):
    try:
        return service.create(session.user, payload.to_domain(), request_id=idempotency_key)
    except AssignmentServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="ASSIGNMENT_SERVICE_UNAVAILABLE") from error
    except AssignmentDuplicateError as error:
        raise HTTPException(status_code=409, detail="ASSIGNMENT_DUPLICATE") from error
    except AssignmentNotFoundError as error:
        raise HTTPException(status_code=404, detail="RELATED_RECORD_NOT_FOUND") from error
    except PermissionError as error:
        raise HTTPException(status_code=403, detail="FORBIDDEN") from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error:
        raise HTTPException(status_code=409, detail="MUTATION_CONFLICT") from error


@router.patch("/{assignment_id}", operation_id="updateAssignment", response_model=AssignmentMutationResult)
def update_assignment(assignment_id: Annotated[UUID, Path(alias="assignmentId")], payload: AssignmentPatch, idempotency_key: UUID = Header(alias="Idempotency-Key"),
                      expected_version: int = Header(alias="If-Match-Version", ge=1),
                      session: AuthenticatedSession = Depends(current_session), _csrf: str = Depends(require_csrf),
                      service: AssignmentService | UnavailableAssignmentService = Depends(get_assignment_service)):
    try:
        return service.update(session.user, assignment_id, payload.to_patch(), expected_version=expected_version, request_id=idempotency_key)
    except AssignmentServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="ASSIGNMENT_SERVICE_UNAVAILABLE") from error
    except AssignmentNotFoundError as error:
        raise HTTPException(status_code=404, detail="NOT_FOUND") from error
    except PermissionError as error:
        raise HTTPException(status_code=403, detail="FORBIDDEN") from error
    except AssignmentMutationValidationError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error:
        raise HTTPException(status_code=409, detail="VERSION_CONFLICT" if isinstance(error, RepositoryVersionConflict) else "MUTATION_CONFLICT") from error
