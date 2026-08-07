from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Path, status
from pydantic import BaseModel, ConfigDict, Field

from app.auth.dependencies import require_admin_session, require_csrf
from app.auth.models import AuthenticatedSession
from app.models.enums import Role
from app.repositories.transactional import IdempotencyConflict, RepositoryVersionConflict
from app.services.users import (
    UnavailableUserAccessService, UserAccessConflict, UserAccessCreate, UserAccessMutationResult,
    UserAccessNotFoundError, UserAccessService, UserAccessServiceUnavailable,
)
from app.runtime import get_runtime_repository

router = APIRouter(prefix="/users", tags=["users"])


class UserAccessInput(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    google_subject: str = Field(alias="googleSubject", min_length=1)
    email: str = Field(min_length=3)
    display_name: str = Field(alias="displayName", min_length=1)
    role: Role
    colleague_id: UUID | None = Field(default=None, alias="colleagueId")
    active: bool

    def to_domain(self) -> UserAccessCreate:
        return UserAccessCreate.model_validate(self.model_dump())


class UserAccessPatch(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    email: str | None = Field(default=None, min_length=3)
    display_name: str | None = Field(default=None, alias="displayName", min_length=1)
    role: Role | None = None
    colleague_id: UUID | None = Field(default=None, alias="colleagueId")
    active: bool | None = None

    def to_patch(self) -> dict[str, object]:
        names = {"email": "Email", "display_name": "DisplayName", "role": "Role", "colleague_id": "ColleagueID", "active": "Active"}
        return {names[key]: (value.value if isinstance(value, Role) else str(value) if isinstance(value, UUID) else value)
                for key, value in self.model_dump(exclude_unset=True).items()}


def get_user_access_service() -> UserAccessService | UnavailableUserAccessService:
    repo = get_runtime_repository()
    return UserAccessService(repo) if repo else UnavailableUserAccessService()


@router.get("", operation_id="listUsers", response_model=list[dict[str, object]])
def list_users(
    _session: AuthenticatedSession = Depends(require_admin_session),
    service: UserAccessService | UnavailableUserAccessService = Depends(get_user_access_service),
) -> list[dict[str, object]]:
    try:
        return service.list()
    except UserAccessServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="USER_SERVICE_UNAVAILABLE") from error


@router.post("", operation_id="createUserAccess", response_model=UserAccessMutationResult, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserAccessInput,
    idempotency_key: UUID = Header(alias="Idempotency-Key"),
    session: AuthenticatedSession = Depends(require_admin_session),
    _csrf_token: str = Depends(require_csrf),
    service: UserAccessService | UnavailableUserAccessService = Depends(get_user_access_service),
) -> UserAccessMutationResult:
    try:
        return service.create(session.user, payload.to_domain(), request_id=idempotency_key)
    except UserAccessServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="USER_SERVICE_UNAVAILABLE") from error
    except UserAccessConflict as error:
        raise HTTPException(status_code=409, detail="AUTHORIZATION_CONFLICT") from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error:
        raise HTTPException(status_code=409, detail="MUTATION_CONFLICT") from error


@router.patch("/{user_id}", operation_id="updateUserAccess", response_model=UserAccessMutationResult)
def update_user(
    user_id: Annotated[UUID, Path(alias="userId")],
    payload: UserAccessPatch,
    idempotency_key: UUID = Header(alias="Idempotency-Key"),
    expected_version: int = Header(alias="If-Match-Version", ge=1),
    session: AuthenticatedSession = Depends(require_admin_session),
    _csrf_token: str = Depends(require_csrf),
    service: UserAccessService | UnavailableUserAccessService = Depends(get_user_access_service),
) -> UserAccessMutationResult:
    try:
        return service.update(session.user, user_id, payload.to_patch(), expected_version=expected_version, request_id=idempotency_key)
    except UserAccessServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="USER_SERVICE_UNAVAILABLE") from error
    except UserAccessNotFoundError as error:
        raise HTTPException(status_code=404, detail="NOT_FOUND") from error
    except UserAccessConflict as error:
        raise HTTPException(status_code=409, detail="AUTHORIZATION_CONFLICT") from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error:
        raise HTTPException(status_code=409, detail="VERSION_CONFLICT" if isinstance(error, RepositoryVersionConflict) else "MUTATION_CONFLICT") from error
