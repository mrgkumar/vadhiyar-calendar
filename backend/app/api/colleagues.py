from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Path, status
from pydantic import BaseModel, ConfigDict, Field

from app.api.clients import ContactInput, ContactPatchBody
from app.auth.dependencies import current_session, require_admin_session, require_csrf
from app.auth.models import AuthenticatedSession
from app.models.enums import RecordState
from app.repositories.transactional import IdempotencyConflict, RepositoryVersionConflict
from app.services.colleagues import (
    ColleagueCreate, ColleagueContactResult, ColleagueContactService, ColleagueDetail, ColleagueMutationResult,
    ColleagueMutationService, ColleagueNotFoundError, ColleagueReadService,
    ColleagueServiceUnavailable, UnavailableColleagueContactService, UnavailableColleagueService,
)
from app.runtime import get_runtime_repository

router = APIRouter(prefix="/colleagues", tags=["colleagues"])


class ColleagueInput(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    display_name: str = Field(alias="displayName", min_length=1)
    role_description: str | None = Field(default=None, alias="roleDescription")
    seniority: str | None = None
    area: str | None = None
    notes: str | None = None
    record_state: RecordState = Field(alias="recordState")

    def to_domain(self) -> ColleagueCreate:
        return ColleagueCreate.model_validate(self.model_dump())


class ColleaguePatch(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    display_name: str | None = Field(default=None, alias="displayName")
    role_description: str | None = Field(default=None, alias="roleDescription")
    seniority: str | None = None
    area: str | None = None
    notes: str | None = None
    record_state: RecordState | None = Field(default=None, alias="recordState")

    def to_patch(self) -> dict[str, object]:
        names = {"display_name": "DisplayName", "role_description": "RoleDescription", "seniority": "Seniority",
                 "area": "Area", "notes": "Notes", "record_state": "RecordState"}
        return {names[key]: (value.value if isinstance(value, RecordState) else value)
                for key, value in self.model_dump(exclude_unset=True).items()}


def get_colleague_service() -> ColleagueReadService | ColleagueMutationService | UnavailableColleagueService:
    repo = get_runtime_repository()
    return ColleagueReadService(repo) if repo else UnavailableColleagueService()


def get_colleague_contact_service() -> ColleagueContactService | UnavailableColleagueContactService:
    repo = get_runtime_repository()
    return ColleagueContactService(repo) if repo else UnavailableColleagueContactService()


@router.get("", operation_id="listColleagues", response_model=list[dict[str, object]])
def list_colleagues(
    session: AuthenticatedSession = Depends(current_session),
    service: ColleagueReadService | UnavailableColleagueService = Depends(get_colleague_service),
) -> list[dict[str, object]]:
    try:
        return service.list(session.user)
    except ColleagueServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="COLLEAGUE_SERVICE_UNAVAILABLE") from error


@router.post("", operation_id="createColleague", response_model=ColleagueMutationResult, status_code=status.HTTP_201_CREATED)
def create_colleague(
    payload: ColleagueInput,
    idempotency_key: UUID = Header(alias="Idempotency-Key"),
    session: AuthenticatedSession = Depends(require_admin_session),
    _csrf_token: str = Depends(require_csrf),
    service: ColleagueMutationService | UnavailableColleagueService = Depends(get_colleague_service),
) -> ColleagueMutationResult:
    try:
        return service.create(session.user, payload.to_domain(), request_id=idempotency_key)
    except ColleagueServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="COLLEAGUE_SERVICE_UNAVAILABLE") from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error:
        raise HTTPException(status_code=409, detail="MUTATION_CONFLICT") from error


@router.get("/{colleague_id}", operation_id="getColleague", response_model=ColleagueDetail)
def get_colleague(
    colleague_id: Annotated[UUID, Path(alias="colleagueId")],
    session: AuthenticatedSession = Depends(current_session),
    service: ColleagueReadService | UnavailableColleagueService = Depends(get_colleague_service),
) -> ColleagueDetail:
    try:
        result = service.get(session.user, colleague_id)
    except ColleagueServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="COLLEAGUE_SERVICE_UNAVAILABLE") from error
    if result is None:
        raise HTTPException(status_code=404, detail="NOT_FOUND")
    return result


@router.patch("/{colleague_id}", operation_id="updateColleague", response_model=ColleagueMutationResult)
def update_colleague(
    colleague_id: Annotated[UUID, Path(alias="colleagueId")],
    payload: ColleaguePatch,
    idempotency_key: UUID = Header(alias="Idempotency-Key"),
    expected_version: int = Header(alias="If-Match-Version", ge=1),
    session: AuthenticatedSession = Depends(require_admin_session),
    _csrf_token: str = Depends(require_csrf),
    service: ColleagueMutationService | UnavailableColleagueService = Depends(get_colleague_service),
) -> ColleagueMutationResult:
    try:
        return service.update(session.user, colleague_id, payload.to_patch(), expected_version=expected_version, request_id=idempotency_key)
    except ColleagueServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="COLLEAGUE_SERVICE_UNAVAILABLE") from error
    except ColleagueNotFoundError as error:
        raise HTTPException(status_code=404, detail="NOT_FOUND") from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error:
        raise HTTPException(status_code=409, detail="VERSION_CONFLICT" if isinstance(error, RepositoryVersionConflict) else "MUTATION_CONFLICT") from error


@router.get("/{colleague_id}/contacts", operation_id="listColleagueContacts", response_model=list[dict[str, object]])
def list_colleague_contacts(
    colleague_id: Annotated[UUID, Path(alias="colleagueId")],
    session: AuthenticatedSession = Depends(current_session),
    service: ColleagueContactService | UnavailableColleagueContactService = Depends(get_colleague_contact_service),
) -> list[dict[str, object]]:
    try:
        return service.list(session.user, colleague_id)
    except ColleagueServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="COLLEAGUE_SERVICE_UNAVAILABLE") from error
    except ColleagueNotFoundError as error:
        raise HTTPException(status_code=404, detail="NOT_FOUND") from error


@router.post("/{colleague_id}/contacts", operation_id="createColleagueContact", response_model=ColleagueContactResult, status_code=status.HTTP_201_CREATED)
def create_colleague_contact(
    colleague_id: Annotated[UUID, Path(alias="colleagueId")],
    payload: ContactInput,
    idempotency_key: UUID = Header(alias="Idempotency-Key"),
    session: AuthenticatedSession = Depends(require_admin_session),
    _csrf_token: str = Depends(require_csrf),
    service: ColleagueContactService | UnavailableColleagueContactService = Depends(get_colleague_contact_service),
) -> ColleagueContactResult:
    try:
        return service.create(session.user, colleague_id, payload.to_domain(), request_id=idempotency_key)
    except ColleagueServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="COLLEAGUE_SERVICE_UNAVAILABLE") from error
    except ColleagueNotFoundError as error:
        raise HTTPException(status_code=404, detail="NOT_FOUND") from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error:
        raise HTTPException(status_code=409, detail="MUTATION_CONFLICT") from error


@router.patch("/{colleague_id}/contacts/{contact_id}", operation_id="updateColleagueContact", response_model=ColleagueContactResult)
def update_colleague_contact(
    colleague_id: Annotated[UUID, Path(alias="colleagueId")],
    contact_id: Annotated[UUID, Path(alias="contactId")],
    payload: ContactPatchBody,
    idempotency_key: UUID = Header(alias="Idempotency-Key"),
    expected_version: int = Header(alias="If-Match-Version", ge=1),
    session: AuthenticatedSession = Depends(require_admin_session),
    _csrf_token: str = Depends(require_csrf),
    service: ColleagueContactService | UnavailableColleagueContactService = Depends(get_colleague_contact_service),
) -> ColleagueContactResult:
    try:
        return service.update(session.user, colleague_id, contact_id, payload.to_patch(), expected_version=expected_version, request_id=idempotency_key)
    except ColleagueServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="COLLEAGUE_SERVICE_UNAVAILABLE") from error
    except ColleagueNotFoundError as error:
        raise HTTPException(status_code=404, detail="NOT_FOUND") from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error:
        raise HTTPException(status_code=409, detail="VERSION_CONFLICT" if isinstance(error, RepositoryVersionConflict) else "MUTATION_CONFLICT") from error


@router.delete("/{colleague_id}/contacts/{contact_id}", operation_id="archiveColleagueContact", status_code=status.HTTP_204_NO_CONTENT)
def archive_colleague_contact(
    colleague_id: Annotated[UUID, Path(alias="colleagueId")],
    contact_id: Annotated[UUID, Path(alias="contactId")],
    idempotency_key: UUID = Header(alias="Idempotency-Key"),
    expected_version: int = Header(alias="If-Match-Version", ge=1),
    session: AuthenticatedSession = Depends(require_admin_session),
    _csrf_token: str = Depends(require_csrf),
    service: ColleagueContactService | UnavailableColleagueContactService = Depends(get_colleague_contact_service),
) -> None:
    try:
        service.archive(session.user, colleague_id, contact_id, expected_version=expected_version, request_id=idempotency_key)
    except ColleagueServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="COLLEAGUE_SERVICE_UNAVAILABLE") from error
    except ColleagueNotFoundError as error:
        raise HTTPException(status_code=404, detail="NOT_FOUND") from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error:
        raise HTTPException(status_code=409, detail="VERSION_CONFLICT" if isinstance(error, RepositoryVersionConflict) else "MUTATION_CONFLICT") from error
