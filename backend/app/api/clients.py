from __future__ import annotations

import json
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Path, status
from pydantic import BaseModel, ConfigDict, Field

from app.auth.dependencies import current_session, require_admin_session, require_csrf
from app.auth.models import AuthenticatedSession
from app.domain.entities import ClientCreateInput
from app.domain.ritual_profile import parse_ritual_profile
from app.models.enums import ContactType, RecordState
from app.repositories.transactional import IdempotencyConflict, RepositoryVersionConflict, TransactionalInMemorySheetsRepository
from app.services.clients import (
    ClientContactService, ClientContactServiceUnavailable, ContactMutationResult, ContactValidationError,
    ClientCreationResult, ClientCreationService, ClientDetail, ClientMutationResult,
    ClientMutationService, ClientMutationServiceUnavailable, ClientNotFoundError,
    ClientReadService, ClientReadServiceUnavailable, ClientServiceUnavailable,
    UnavailableClientCreationService, UnavailableClientMutationService, UnavailableClientReadService,
    UnavailableClientContactService,
)
from app.services.important_dates import (
    ImportantDateCreate, ImportantDateResult, ImportantDateService,
    ImportantDateServiceUnavailable, UnavailableImportantDateService,
)
from app.runtime import get_runtime_repository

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
    panchangam_ritual_profile: dict[str, object] | None = Field(default=None, alias="panchangamRitualProfile")
    record_state: RecordState = Field(alias="recordState")


class ContactInput(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    contact_type: ContactType = Field(alias="contactType")
    contact_value: str = Field(alias="contactValue", min_length=1)
    label: str | None = None
    is_primary: bool = Field(alias="isPrimary")
    whatsapp_enabled: bool = Field(alias="whatsAppEnabled")

    def to_domain(self):
        from app.domain.entities import ContactInput as DomainContactInput
        return DomainContactInput.model_validate(self.model_dump())


class ContactPatchBody(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    contact_type: ContactType | None = Field(default=None, alias="contactType")
    contact_value: str | None = Field(default=None, alias="contactValue", min_length=1)
    label: str | None = None
    is_primary: bool | None = Field(default=None, alias="isPrimary")
    whatsapp_enabled: bool | None = Field(default=None, alias="whatsAppEnabled")

    def to_patch(self) -> dict[str, object]:
        names = {"contact_type": "ContactType", "contact_value": "ContactValue", "label": "Label",
                 "is_primary": "IsPrimary", "whatsapp_enabled": "WhatsAppEnabled"}
        return {names[key]: (value.value if isinstance(value, ContactType) else value)
                for key, value in self.model_dump(exclude_unset=True).items()}


class ImportantDatePatchBody(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    label: str | None = Field(default=None, min_length=1)
    date_mode: str | None = Field(default=None, alias="dateMode")
    gregorian_month: int | None = Field(default=None, alias="gregorianMonth", ge=1, le=12)
    gregorian_day: int | None = Field(default=None, alias="gregorianDay", ge=1, le=31)
    linked_event_series_id: UUID | None = Field(default=None, alias="linkedEventSeriesId")
    notes: str | None = None

    def to_patch(self) -> dict[str, object]:
        names = {"label": "Label", "date_mode": "DateMode", "gregorian_month": "GregorianMonth", "gregorian_day": "GregorianDay", "linked_event_series_id": "LinkedEventSeriesID", "notes": "Notes"}
        return {names[key]: (value.value if hasattr(value, "value") else str(value) if isinstance(value, UUID) else value) for key, value in self.model_dump(exclude_unset=True).items()}


class ClientCreateBody(BaseModel):
    client: ClientFieldsInput
    contacts: list[ContactInput] = Field(min_length=1)

    def to_domain(self) -> ClientCreateInput:
        data = self.client.model_dump()
        data["contacts"] = [contact.model_dump() for contact in self.contacts]
        return ClientCreateInput.model_validate(data)


class ClientPatchBody(BaseModel):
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
    panchangam_ritual_profile: dict[str, object] | None = Field(default=None, alias="panchangamRitualProfile")
    record_state: RecordState | None = Field(default=None, alias="recordState")

    def to_patch(self) -> dict[str, object]:
        names = {
            "display_name": "DisplayName", "family_name": "FamilyName", "preferred_language": "PreferredLanguage",
            "preferred_contact_method": "PreferredContactMethod", "address_line": "AddressLine", "locality": "Locality",
            "city": "City", "postal_code": "PostalCode", "maps_url": "MapsURL", "general_notes": "GeneralNotes",
            "panchangam_ritual_profile": "PanchangamRitualProfileJSON", "record_state": "RecordState",
        }
        return {names[key]: (value.value if isinstance(value, RecordState) else json.dumps(parse_ritual_profile(value).model_dump(by_alias=True, exclude_none=True), sort_keys=True) if key == "panchangam_ritual_profile" else value)
                for key, value in self.model_dump(exclude_unset=True).items()}


class ClientCreatedResponse(BaseModel):
    client_id: UUID
    contact_ids: list[UUID]
    version: int
    replayed: bool


def get_client_creation_service() -> ClientCreationService | UnavailableClientCreationService:
    repo = get_runtime_repository()
    return ClientCreationService(repo) if repo else UnavailableClientCreationService()


def get_client_read_service() -> ClientReadService | UnavailableClientReadService:
    repo = get_runtime_repository()
    return ClientReadService(repo) if repo else UnavailableClientReadService()


def get_client_mutation_service() -> ClientMutationService | UnavailableClientMutationService:
    repo = get_runtime_repository()
    return ClientMutationService(repo) if repo else UnavailableClientMutationService()


def get_client_contact_service() -> ClientContactService | UnavailableClientContactService:
    repo = get_runtime_repository()
    return ClientContactService(repo) if repo else UnavailableClientContactService()


def get_important_date_service() -> ImportantDateService | UnavailableImportantDateService:
    repo = get_runtime_repository()
    return ImportantDateService(repo) if repo else UnavailableImportantDateService()


@router.get("", operation_id="listClients", response_model=list[dict[str, object]])
def list_clients(
    session: AuthenticatedSession = Depends(current_session),
    service: ClientReadService | UnavailableClientReadService = Depends(get_client_read_service),
) -> list[dict[str, object]]:
    try:
        return service.list(session.user)
    except ClientReadServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="CLIENT_SERVICE_UNAVAILABLE") from error


@router.get("/{client_id}", operation_id="getClient", response_model=ClientDetail)
def get_client(
    client_id: Annotated[UUID, Path(alias="clientId")],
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


@router.patch("/{client_id}", operation_id="updateClient", response_model=ClientMutationResult)
def update_client(
    client_id: Annotated[UUID, Path(alias="clientId")],
    payload: ClientPatchBody,
    idempotency_key: UUID = Header(alias="Idempotency-Key"),
    expected_version: int = Header(alias="If-Match-Version", ge=1),
    session: AuthenticatedSession = Depends(require_admin_session),
    _csrf_token: str = Depends(require_csrf),
    service: ClientMutationService | UnavailableClientMutationService = Depends(get_client_mutation_service),
) -> ClientMutationResult:
    try:
        return service.update(session.user, client_id, payload.to_patch(), expected_version=expected_version,
                              request_id=idempotency_key)
    except ClientMutationServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="CLIENT_SERVICE_UNAVAILABLE") from error
    except ClientNotFoundError as error:
        raise HTTPException(status_code=404, detail="NOT_FOUND") from error
    except PermissionError as error:
        raise HTTPException(status_code=403, detail="FORBIDDEN") from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error:
        raise HTTPException(status_code=409, detail="VERSION_CONFLICT" if isinstance(error, RepositoryVersionConflict) else "MUTATION_CONFLICT") from error


@router.delete("/{client_id}", operation_id="archiveClient", status_code=status.HTTP_204_NO_CONTENT)
def archive_client(
    client_id: Annotated[UUID, Path(alias="clientId")],
    idempotency_key: UUID = Header(alias="Idempotency-Key"),
    expected_version: int = Header(alias="If-Match-Version", ge=1),
    session: AuthenticatedSession = Depends(require_admin_session),
    _csrf_token: str = Depends(require_csrf),
    service: ClientMutationService | UnavailableClientMutationService = Depends(get_client_mutation_service),
) -> None:
    try:
        service.archive(session.user, client_id, expected_version=expected_version, request_id=idempotency_key)
    except ClientMutationServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="CLIENT_SERVICE_UNAVAILABLE") from error
    except ClientNotFoundError as error:
        raise HTTPException(status_code=404, detail="NOT_FOUND") from error
    except PermissionError as error:
        raise HTTPException(status_code=403, detail="FORBIDDEN") from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error:
        raise HTTPException(status_code=409, detail="VERSION_CONFLICT" if isinstance(error, RepositoryVersionConflict) else "MUTATION_CONFLICT") from error


@router.get("/{client_id}/contacts", operation_id="listClientContacts", response_model=list[dict[str, object]])
def list_client_contacts(
    client_id: Annotated[UUID, Path(alias="clientId")],
    session: AuthenticatedSession = Depends(current_session),
    service: ClientContactService | UnavailableClientContactService = Depends(get_client_contact_service),
) -> list[dict[str, object]]:
    try:
        return service.list(session.user, client_id)
    except ClientContactServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="CLIENT_SERVICE_UNAVAILABLE") from error
    except ClientNotFoundError as error:
        raise HTTPException(status_code=404, detail="NOT_FOUND") from error


@router.post("/{client_id}/contacts", operation_id="createClientContact", response_model=ContactMutationResult, status_code=status.HTTP_201_CREATED)
def create_client_contact(
    client_id: Annotated[UUID, Path(alias="clientId")],
    payload: ContactInput,
    idempotency_key: UUID = Header(alias="Idempotency-Key"),
    session: AuthenticatedSession = Depends(require_admin_session),
    _csrf_token: str = Depends(require_csrf),
    service: ClientContactService | UnavailableClientContactService = Depends(get_client_contact_service),
) -> ContactMutationResult:
    try:
        return service.create(session.user, client_id, payload.to_domain(), request_id=idempotency_key)
    except ClientContactServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="CLIENT_SERVICE_UNAVAILABLE") from error
    except ClientNotFoundError as error:
        raise HTTPException(status_code=404, detail="NOT_FOUND") from error
    except ContactValidationError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except PermissionError as error:
        raise HTTPException(status_code=403, detail="FORBIDDEN") from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error:
        raise HTTPException(status_code=409, detail="MUTATION_CONFLICT") from error


@router.patch("/{client_id}/contacts/{contact_id}", operation_id="updateClientContact", response_model=ContactMutationResult)
def update_client_contact(
    client_id: Annotated[UUID, Path(alias="clientId")],
    contact_id: Annotated[UUID, Path(alias="contactId")],
    payload: ContactPatchBody,
    idempotency_key: UUID = Header(alias="Idempotency-Key"),
    expected_version: int = Header(alias="If-Match-Version", ge=1),
    session: AuthenticatedSession = Depends(require_admin_session),
    _csrf_token: str = Depends(require_csrf),
    service: ClientContactService | UnavailableClientContactService = Depends(get_client_contact_service),
) -> ContactMutationResult:
    try:
        return service.update(session.user, client_id, contact_id, payload.to_patch(), expected_version=expected_version,
                              request_id=idempotency_key)
    except ClientContactServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="CLIENT_SERVICE_UNAVAILABLE") from error
    except ClientNotFoundError as error:
        raise HTTPException(status_code=404, detail="NOT_FOUND") from error
    except ContactValidationError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except PermissionError as error:
        raise HTTPException(status_code=403, detail="FORBIDDEN") from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error:
        raise HTTPException(status_code=409, detail="VERSION_CONFLICT" if isinstance(error, RepositoryVersionConflict) else "MUTATION_CONFLICT") from error


@router.delete("/{client_id}/contacts/{contact_id}", operation_id="archiveClientContact", status_code=status.HTTP_204_NO_CONTENT)
def archive_client_contact(
    client_id: Annotated[UUID, Path(alias="clientId")],
    contact_id: Annotated[UUID, Path(alias="contactId")],
    idempotency_key: UUID = Header(alias="Idempotency-Key"),
    expected_version: int = Header(alias="If-Match-Version", ge=1),
    session: AuthenticatedSession = Depends(require_admin_session),
    _csrf_token: str = Depends(require_csrf),
    service: ClientContactService | UnavailableClientContactService = Depends(get_client_contact_service),
) -> None:
    try:
        service.archive(session.user, client_id, contact_id, expected_version=expected_version, request_id=idempotency_key)
    except ClientContactServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="CLIENT_SERVICE_UNAVAILABLE") from error
    except ClientNotFoundError as error:
        raise HTTPException(status_code=404, detail="NOT_FOUND") from error
    except PermissionError as error:
        raise HTTPException(status_code=403, detail="FORBIDDEN") from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error:
        raise HTTPException(status_code=409, detail="VERSION_CONFLICT" if isinstance(error, RepositoryVersionConflict) else "MUTATION_CONFLICT") from error


class ImportantDateInput(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    label: str = Field(min_length=1)
    date_mode: str = Field(alias="dateMode")
    gregorian_month: int = Field(alias="gregorianMonth", ge=1, le=12)
    gregorian_day: int = Field(alias="gregorianDay", ge=1, le=31)
    linked_event_series_id: UUID | None = Field(default=None, alias="linkedEventSeriesId")
    notes: str | None = None

    def to_domain(self) -> ImportantDateCreate:
        return ImportantDateCreate.model_validate(self.model_dump())


@router.get("/{client_id}/important-dates", operation_id="listClientImportantDates", response_model=list[dict[str, object]])
def list_client_important_dates(
    client_id: Annotated[UUID, Path(alias="clientId")],
    session: AuthenticatedSession = Depends(current_session),
    service: ImportantDateService | UnavailableImportantDateService = Depends(get_important_date_service),
) -> list[dict[str, object]]:
    try:
        return service.list(session.user, client_id)
    except ImportantDateServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="CLIENT_SERVICE_UNAVAILABLE") from error
    except ClientNotFoundError as error:
        raise HTTPException(status_code=404, detail="NOT_FOUND") from error


@router.post("/{client_id}/important-dates", operation_id="createClientImportantDate", response_model=ImportantDateResult, status_code=status.HTTP_201_CREATED)
def create_client_important_date(
    client_id: Annotated[UUID, Path(alias="clientId")],
    payload: ImportantDateInput,
    idempotency_key: UUID = Header(alias="Idempotency-Key"),
    session: AuthenticatedSession = Depends(require_admin_session),
    _csrf_token: str = Depends(require_csrf),
    service: ImportantDateService | UnavailableImportantDateService = Depends(get_important_date_service),
) -> ImportantDateResult:
    try:
        return service.create(session.user, client_id, payload.to_domain(), request_id=idempotency_key)
    except ImportantDateServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="CLIENT_SERVICE_UNAVAILABLE") from error
    except ClientNotFoundError as error:
        raise HTTPException(status_code=404, detail="NOT_FOUND") from error
    except PermissionError as error:
        raise HTTPException(status_code=403, detail="FORBIDDEN") from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error:
        raise HTTPException(status_code=409, detail="MUTATION_CONFLICT") from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.patch("/{client_id}/important-dates/{important_date_id}", operation_id="updateClientImportantDate", response_model=ImportantDateResult)
def update_client_important_date(
    client_id: Annotated[UUID, Path(alias="clientId")],
    important_date_id: Annotated[UUID, Path(alias="importantDateId")],
    payload: ImportantDatePatchBody,
    idempotency_key: UUID = Header(alias="Idempotency-Key"),
    expected_version: int = Header(alias="If-Match-Version", ge=1),
    session: AuthenticatedSession = Depends(require_admin_session),
    _csrf_token: str = Depends(require_csrf),
    service: ImportantDateService | UnavailableImportantDateService = Depends(get_important_date_service),
) -> ImportantDateResult:
    try:
        return service.update(session.user, client_id, important_date_id, payload.to_patch(), expected_version=expected_version, request_id=idempotency_key)
    except ImportantDateServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="CLIENT_SERVICE_UNAVAILABLE") from error
    except ClientNotFoundError as error:
        raise HTTPException(status_code=404, detail="NOT_FOUND") from error
    except PermissionError as error:
        raise HTTPException(status_code=403, detail="FORBIDDEN") from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error:
        raise HTTPException(status_code=409, detail="VERSION_CONFLICT" if isinstance(error, RepositoryVersionConflict) else "MUTATION_CONFLICT") from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.delete("/{client_id}/important-dates/{important_date_id}", operation_id="archiveClientImportantDate", status_code=status.HTTP_204_NO_CONTENT)
def archive_client_important_date(
    client_id: Annotated[UUID, Path(alias="clientId")],
    important_date_id: Annotated[UUID, Path(alias="importantDateId")],
    idempotency_key: UUID = Header(alias="Idempotency-Key"),
    expected_version: int = Header(alias="If-Match-Version", ge=1),
    session: AuthenticatedSession = Depends(require_admin_session),
    _csrf_token: str = Depends(require_csrf),
    service: ImportantDateService | UnavailableImportantDateService = Depends(get_important_date_service),
) -> None:
    try:
        service.archive(session.user, client_id, important_date_id, expected_version=expected_version, request_id=idempotency_key)
    except ImportantDateServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="CLIENT_SERVICE_UNAVAILABLE") from error
    except ClientNotFoundError as error:
        raise HTTPException(status_code=404, detail="NOT_FOUND") from error
    except PermissionError as error:
        raise HTTPException(status_code=403, detail="FORBIDDEN") from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error:
        raise HTTPException(status_code=409, detail="VERSION_CONFLICT" if isinstance(error, RepositoryVersionConflict) else "MUTATION_CONFLICT") from error


@router.post("", operation_id="createClient", response_model=ClientCreatedResponse, status_code=status.HTTP_201_CREATED)
def create_client(
    payload: ClientCreateBody,
    idempotency_key: UUID = Header(alias="Idempotency-Key"),
    session: AuthenticatedSession = Depends(require_admin_session),
    _csrf_token: str = Depends(require_csrf),
    service: ClientCreationService | UnavailableClientCreationService = Depends(get_client_creation_service),
) -> ClientCreatedResponse:
    try:
        result: ClientCreationResult = service.create_for_user(
            session.user, payload.to_domain(), request_id=idempotency_key,
        )
    except ClientServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="CLIENT_SERVICE_UNAVAILABLE") from error
    except PermissionError as error:
        raise HTTPException(status_code=403, detail="FORBIDDEN") from error
    except (IdempotencyConflict, RepositoryVersionConflict) as error:
        raise HTTPException(status_code=409, detail="MUTATION_CONFLICT") from error
    return ClientCreatedResponse.model_validate(result.model_dump())
