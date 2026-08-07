from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field

from app.auth.dependencies import current_session, require_admin_session, require_csrf
from app.auth.models import AuthenticatedSession
from app.domain.entities import ClientCreateInput
from app.models.enums import ContactType, RecordState
from app.repositories.transactional import IdempotencyConflict, RepositoryVersionConflict, TransactionalInMemorySheetsRepository
from app.services.clients import (
    ClientCreationResult, ClientCreationService, ClientDetail, ClientReadService,
    ClientReadServiceUnavailable, ClientServiceUnavailable, UnavailableClientCreationService,
    UnavailableClientReadService,
)

router = APIRouter(prefix="/clients", tags=["clients"])


class ClientFieldsInput(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    display_name: str | None = Field(default=None, alias="displayName")
    family_name: str | None = Field(default=None, alias="familyName")
    preferred_language: str | None = Field(default=None, alias="preferredLanguage")
    preferred_contact_method: str | None = Field(default=None, alias="preferredContactMethod")
    address_line: str | None = Field(default=None, alias="addressLine")
    locality: str | None = None
    city: str | None = None
    postal_code: str | None = Field(default=None, alias="postalCode")
    maps_url: str | None = Field(default=None, alias="mapsUrl")
    general_notes: str | None = Field(default=None, alias="generalNotes")
    record_state: RecordState = Field(alias="recordState")


class ContactInput(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    contact_type: ContactType = Field(alias="contactType")
    contact_value: str = Field(alias="contactValue", min_length=1)
    label: str | None = None
    is_primary: bool = Field(alias="isPrimary")
    whatsapp_enabled: bool = Field(alias="whatsAppEnabled")


class ClientCreateBody(BaseModel):
    client: ClientFieldsInput
    contacts: list[ContactInput] = Field(min_length=1)

    def to_domain(self) -> ClientCreateInput:
        data = self.client.model_dump()
        data["contacts"] = [contact.model_dump() for contact in self.contacts]
        return ClientCreateInput.model_validate(data)


class ClientCreatedResponse(BaseModel):
    client_id: UUID
    contact_ids: list[UUID]
    version: int
    replayed: bool


def get_client_creation_service() -> ClientCreationService | UnavailableClientCreationService:
    return UnavailableClientCreationService()


def get_client_read_service() -> ClientReadService | UnavailableClientReadService:
    return UnavailableClientReadService()


@router.get("", response_model=list[dict[str, object]])
def list_clients(
    session: AuthenticatedSession = Depends(current_session),
    service: ClientReadService | UnavailableClientReadService = Depends(get_client_read_service),
) -> list[dict[str, object]]:
    try:
        return service.list(session.user)
    except ClientReadServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="CLIENT_SERVICE_UNAVAILABLE") from error


@router.get("/{client_id}", response_model=ClientDetail)
def get_client(
    client_id: UUID,
    session: AuthenticatedSession = Depends(current_session),
    service: ClientReadService | UnavailableClientReadService = Depends(get_client_read_service),
) -> ClientDetail:
    try:
        result = service.get(session.user, client_id)
    except ClientReadServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="CLIENT_SERVICE_UNAVAILABLE") from error
    if result is None:
        raise HTTPException(status_code=404, detail="NOT_FOUND")
    return result


@router.post("", response_model=ClientCreatedResponse, status_code=status.HTTP_201_CREATED)
def create_client(
    payload: ClientCreateBody,
    idempotency_key: UUID = Header(alias="Idempotency-Key"),
    session: AuthenticatedSession = Depends(require_admin_session),
    _csrf_token: str = Depends(require_csrf),
    service: ClientCreationService | UnavailableClientCreationService = Depends(get_client_creation_service),
) -> ClientCreatedResponse:
    try:
        result: ClientCreationResult = service.create(
            payload.to_domain(), request_id=idempotency_key,
            user_id=session.user.user_id, user_email=session.user.email,
        )
    except ClientServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="CLIENT_SERVICE_UNAVAILABLE") from error
    except (IdempotencyConflict, RepositoryVersionConflict) as error:
        raise HTTPException(status_code=409, detail="MUTATION_CONFLICT") from error
    return ClientCreatedResponse.model_validate(result.model_dump())
