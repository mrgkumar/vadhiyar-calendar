from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

from pydantic import BaseModel

from app.domain.entities import ClientCreateInput, ContactInput
from app.domain.ritual_profile import parse_ritual_profile
from app.auth.models import ApplicationUser
from app.authorization.policy import project_client
from app.models.enums import ContactType, Role
from app.repositories.transactional import MutationRequest, RepositoryVersionConflict, TransactionalInMemorySheetsRepository


class ClientCreationResult(BaseModel):
    client_id: UUID
    contact_ids: list[UUID]
    version: int
    replayed: bool = False


class ClientCreationService:
    def __init__(self, repository: TransactionalInMemorySheetsRepository) -> None:
        self.repository = repository

    def create(self, input_data: ClientCreateInput, *, request_id: UUID,
               user_id: UUID | None = None, user_email: str | None = None,
               now: datetime | None = None) -> ClientCreationResult:
        # Stable IDs make a retried root request replay the same aggregate.
        client_id = uuid5(NAMESPACE_URL, f"vadhiyar/client/{request_id}")
        contact_ids = [uuid5(NAMESPACE_URL, f"vadhiyar/contact/{request_id}/{index}")
                       for index in range(len(input_data.contacts))]
        existing_client = self.repository.get_row("Clients", client_id)
        timestamp = (existing_client or {}).get("CreatedAt") or (now or datetime.now(UTC)).astimezone(UTC).isoformat()
        actor = str(user_id) if user_id else "system"
        client = input_data.model_dump(mode="json")
        client_request = MutationRequest(
            request_id=uuid5(NAMESPACE_URL, f"{request_id}/client"), user_id=user_id,
            user_email=user_email, action="client.create", entity_type="Clients",
            entity_id=client_id, operation="CREATE", record={
                "ClientID": str(client_id), "DisplayName": client["display_name"], "FamilyName": client["family_name"],
                "PreferredLanguage": client["preferred_language"], "PreferredContactMethod": client["preferred_contact_method"],
                "AddressLine": client["address_line"], "Locality": client["locality"], "City": client["city"],
                "PostalCode": client["postal_code"], "MapsURL": client["maps_url"], "GeneralNotes": client["general_notes"],
                "PanchangamRitualProfileJSON": json.dumps(parse_ritual_profile(input_data.panchangam_ritual_profile).model_dump(by_alias=True, exclude_none=True), sort_keys=True),
                "RecordState": client["record_state"], "Version": 1, "CreatedAt": timestamp, "CreatedBy": actor,
                "UpdatedAt": timestamp, "UpdatedBy": actor, "DeletedAt": None,
            })
        contact_requests: list[MutationRequest] = []
        for contact_id, contact in zip(contact_ids, client["contacts"], strict=True):
            contact_requests.append(MutationRequest(
                request_id=uuid5(NAMESPACE_URL, f"{request_id}/contact/{contact_id}"), user_id=user_id,
                user_email=user_email, action="client-contact.create", entity_type="ClientContacts",
                entity_id=contact_id, operation="CREATE", record={
                    "ClientContactID": str(contact_id), "ClientID": str(client_id), "ContactType": contact["contact_type"],
                    "Label": contact["label"], "ContactValue": contact["contact_value"], "NormalizedValue": contact["contact_value"],
                    "IsPrimary": contact["is_primary"], "WhatsAppEnabled": contact["whatsapp_enabled"], "RecordState": "ACTIVE",
                    "Version": 1, "CreatedAt": timestamp, "CreatedBy": actor, "UpdatedAt": timestamp,
                    "UpdatedBy": actor, "DeletedAt": None,
                }))
        results = self.repository.apply_batch([client_request, *contact_requests], now=now)
        return ClientCreationResult(client_id=client_id, contact_ids=contact_ids,
                                    version=results[0].version,
                                    replayed=all(result.replayed for result in results))

    def create_for_user(self, user: ApplicationUser, input_data: ClientCreateInput, *, request_id: UUID,
                        now: datetime | None = None) -> ClientCreationResult:
        if user.role is not Role.ADMIN:
            raise PermissionError("only administrators may create clients")
        return self.create(input_data, request_id=request_id, user_id=user.user_id, user_email=user.email, now=now)


class ClientServiceUnavailable(RuntimeError):
    pass


class UnavailableClientCreationService:
    def create(self, *args, **kwargs) -> ClientCreationResult:
        raise ClientServiceUnavailable("authoritative client repository is not configured")

    def create_for_user(self, *args, **kwargs) -> ClientCreationResult:
        raise ClientServiceUnavailable("authoritative client repository is not configured")


class ClientNotFoundError(KeyError):
    pass


class ClientMutationResult(BaseModel):
    client_id: UUID
    version: int
    replayed: bool = False


class ClientMutationService:
    def __init__(self, repository: TransactionalInMemorySheetsRepository) -> None:
        self.repository = repository

    def update(self, user: ApplicationUser, client_id: UUID, patch: dict[str, Any], *, expected_version: int,
               request_id: UUID, now: datetime | None = None) -> ClientMutationResult:
        self._require_admin(user)
        existing = self.repository.get_row("Clients", client_id)
        if existing is None or existing.get("DeletedAt"):
            raise ClientNotFoundError(client_id)
        result = self.repository.apply(MutationRequest(
            request_id=request_id, user_id=user.user_id, user_email=user.email,
            action="client.update", entity_type="Clients", entity_id=client_id,
            operation="UPDATE", record=patch, expected_version=expected_version,
        ), now=now)
        return ClientMutationResult(client_id=client_id, version=result.version, replayed=result.replayed)

    def archive(self, user: ApplicationUser, client_id: UUID, *, expected_version: int, request_id: UUID,
                now: datetime | None = None) -> ClientMutationResult:
        self._require_admin(user)
        existing = self.repository.get_row("Clients", client_id)
        if existing is None or existing.get("DeletedAt"):
            raise ClientNotFoundError(client_id)
        result = self.repository.apply(MutationRequest(
            request_id=request_id, user_id=user.user_id, user_email=user.email,
            action="client.archive", entity_type="Clients", entity_id=client_id,
            operation="DELETE", record={}, expected_version=expected_version,
        ), now=now)
        return ClientMutationResult(client_id=client_id, version=result.version, replayed=result.replayed)

    @staticmethod
    def _require_admin(user: ApplicationUser) -> None:
        if user.role is not Role.ADMIN:
            raise PermissionError("only administrators may mutate clients")


class ClientMutationServiceUnavailable(RuntimeError):
    pass


class UnavailableClientMutationService:
    def update(self, *args, **kwargs) -> ClientMutationResult:
        raise ClientMutationServiceUnavailable("authoritative client repository is not configured")

    def archive(self, *args, **kwargs) -> ClientMutationResult:
        raise ClientMutationServiceUnavailable("authoritative client repository is not configured")


class ContactValidationError(ValueError):
    pass


class ContactMutationResult(BaseModel):
    contact_id: UUID
    version: int
    replayed: bool = False


class ClientContactService:
    def __init__(self, repository: TransactionalInMemorySheetsRepository) -> None:
        self.repository = repository

    def list(self, user: ApplicationUser, client_id: UUID) -> list[dict[str, Any]]:
        self._require_visible_client(user, client_id)
        return [dict(row) for row in self.repository.list_rows("ClientContacts")
                if str(row.get("ClientID")) == str(client_id) and not row.get("DeletedAt")]

    def create(self, user: ApplicationUser, client_id: UUID, contact: ContactInput, *, request_id: UUID,
               now: datetime | None = None) -> ContactMutationResult:
        if user.role is not Role.ADMIN:
            raise PermissionError("only administrators may mutate client contacts")
        contact_id = uuid5(NAMESPACE_URL, f"vadhiyar/contact/{request_id}")
        existing = self.repository.get_row("ClientContacts", contact_id)
        timestamp = (existing or {}).get("CreatedAt") or (now or datetime.now(UTC)).astimezone(UTC).isoformat()
        actor = str(user.user_id)
        request = MutationRequest(
            request_id=request_id, user_id=user.user_id, user_email=user.email,
            action="client-contact.create", entity_type="ClientContacts", entity_id=contact_id,
            operation="CREATE", record=self._record(contact_id, client_id, contact, timestamp, actor),
        )
        if self.repository.get_processed(request_id) is not None:
            result = self.repository.apply(request, now=now)
        else:
            self._require_client(client_id)
            self._validate_contact(client_id, contact, exclude_id=contact_id)
            result = self.repository.apply(request, now=now)
        return ContactMutationResult(contact_id=contact_id, version=result.version, replayed=result.replayed)

    def update(self, user: ApplicationUser, client_id: UUID, contact_id: UUID, patch: dict[str, Any], *,
               expected_version: int, request_id: UUID, now: datetime | None = None) -> ContactMutationResult:
        if user.role is not Role.ADMIN:
            raise PermissionError("only administrators may mutate client contacts")
        self._require_client(client_id)
        existing = self.repository.get_row("ClientContacts", contact_id)
        if existing is None or existing.get("DeletedAt") or str(existing.get("ClientID")) != str(client_id):
            raise ClientNotFoundError(contact_id)
        merged = dict(existing)
        merged.update(patch)
        contact = ContactInput(contact_type=ContactType(str(merged["ContactType"])),
                               contact_value=str(merged["ContactValue"]), label=merged.get("Label"),
                               is_primary=_as_bool(merged.get("IsPrimary")), whatsapp_enabled=_as_bool(merged.get("WhatsAppEnabled")))
        self._validate_contact(client_id, contact, exclude_id=contact_id)
        patch = dict(patch)
        patch.update({"ContactType": contact.contact_type.value, "ContactValue": contact.contact_value,
                      "NormalizedValue": contact.contact_value})
        result = self.repository.apply(MutationRequest(
            request_id=request_id, user_id=user.user_id, user_email=user.email,
            action="client-contact.update", entity_type="ClientContacts", entity_id=contact_id,
            operation="UPDATE", record=patch, expected_version=expected_version,
        ), now=now)
        return ContactMutationResult(contact_id=contact_id, version=result.version, replayed=result.replayed)

    def archive(self, user: ApplicationUser, client_id: UUID, contact_id: UUID, *, expected_version: int,
                request_id: UUID, now: datetime | None = None) -> ContactMutationResult:
        if user.role is not Role.ADMIN:
            raise PermissionError("only administrators may mutate client contacts")
        self._require_client(client_id)
        existing = self.repository.get_row("ClientContacts", contact_id)
        if existing is None or existing.get("DeletedAt") or str(existing.get("ClientID")) != str(client_id):
            raise ClientNotFoundError(contact_id)
        result = self.repository.apply(MutationRequest(
            request_id=request_id, user_id=user.user_id, user_email=user.email,
            action="client-contact.archive", entity_type="ClientContacts", entity_id=contact_id,
            operation="DELETE", record={}, expected_version=expected_version,
        ), now=now)
        return ContactMutationResult(contact_id=contact_id, version=result.version, replayed=result.replayed)

    def _require_client(self, client_id: UUID) -> None:
        client = self.repository.get_row("Clients", client_id)
        if client is None or client.get("DeletedAt"):
            raise ClientNotFoundError(client_id)

    def _require_visible_client(self, user: ApplicationUser, client_id: UUID) -> None:
        if ClientReadService(self.repository).get(user, client_id) is None:
            raise ClientNotFoundError(client_id)

    def _validate_contact(self, client_id: UUID, contact: ContactInput, *, exclude_id: UUID | None) -> None:
        rows = self.repository.list_rows("ClientContacts")
        active = [row for row in rows if str(row.get("ClientID")) == str(client_id)
                  and not row.get("DeletedAt") and str(row.get("ClientContactID")) != str(exclude_id)]
        if contact.contact_type is ContactType.PHONE and any(row.get("NormalizedValue") == contact.contact_value for row in active):
            raise ContactValidationError("duplicate phone contact is not allowed")
        if contact.is_primary and any(_as_bool(row.get("IsPrimary")) for row in active):
            raise ContactValidationError("only one primary contact is allowed")

    @staticmethod
    def _record(contact_id: UUID, client_id: UUID, contact: ContactInput, timestamp: str, actor: str) -> dict[str, Any]:
        return {
            "ClientContactID": str(contact_id), "ClientID": str(client_id), "ContactType": contact.contact_type.value,
            "Label": contact.label, "ContactValue": contact.contact_value, "NormalizedValue": contact.contact_value,
            "IsPrimary": contact.is_primary, "WhatsAppEnabled": contact.whatsapp_enabled, "RecordState": "ACTIVE",
            "Version": 1, "CreatedAt": timestamp, "CreatedBy": actor, "UpdatedAt": timestamp,
            "UpdatedBy": actor, "DeletedAt": None,
        }


def _as_bool(value: Any) -> bool:
    return value is True or str(value).strip().upper() in {"TRUE", "1", "YES"}


class ClientContactServiceUnavailable(RuntimeError):
    pass


class UnavailableClientContactService:
    def list(self, *args, **kwargs):
        raise ClientContactServiceUnavailable("authoritative client repository is not configured")

    def create(self, *args, **kwargs):
        raise ClientContactServiceUnavailable("authoritative client repository is not configured")

    def update(self, *args, **kwargs):
        raise ClientContactServiceUnavailable("authoritative client repository is not configured")

    def archive(self, *args, **kwargs):
        raise ClientContactServiceUnavailable("authoritative client repository is not configured")


class ClientQueryRepository(Protocol):
    def list_rows(self, sheet_name: str) -> list[dict[str, Any]]: ...


class ClientDetail(BaseModel):
    client: dict[str, Any]
    contacts: list[dict[str, Any]]
    important_dates: list[dict[str, Any]]


class ClientReadService:
    def __init__(self, repository: ClientQueryRepository) -> None:
        self.repository = repository

    def list(self, user: ApplicationUser) -> list[dict[str, Any]]:
        authorized_ids = self._authorized_client_ids(user)
        result: list[dict[str, Any]] = []
        for row in self.repository.list_rows("Clients"):
            if row.get("DeletedAt"):
                continue
            projected = project_client(user, row, authorized_client_ids=authorized_ids)
            if projected is not None:
                result.append(projected)
        return result

    def get(self, user: ApplicationUser, client_id: UUID) -> ClientDetail | None:
        row = next((candidate for candidate in self.repository.list_rows("Clients")
                    if str(candidate.get("ClientID")) == str(client_id) and not candidate.get("DeletedAt")), None)
        if row is None:
            return None
        projected = project_client(user, row, authorized_client_ids=self._authorized_client_ids(user))
        if projected is None:
            return None
        contacts = [dict(contact) for contact in self.repository.list_rows("ClientContacts")
                    if str(contact.get("ClientID")) == str(client_id) and not contact.get("DeletedAt")]
        dates = [dict(item) for item in self.repository.list_rows("ClientImportantDates")
                 if str(item.get("ClientID")) == str(client_id) and not item.get("DeletedAt")]
        return ClientDetail(client=projected, contacts=contacts, important_dates=dates)

    def _authorized_client_ids(self, user: ApplicationUser) -> set[str]:
        if user.role is Role.ADMIN:
            return {str(row.get("ClientID")) for row in self.repository.list_rows("Clients")}
        assigned_event_ids = {str(row.get("EventID")) for row in self.repository.list_rows("EventAssignments")
                              if str(row.get("ColleagueID")) == str(user.colleague_id) and not row.get("DeletedAt")}
        return {str(row.get("ClientID")) for row in self.repository.list_rows("Events")
                if str(row.get("EventID")) in assigned_event_ids and not row.get("DeletedAt")}


class ClientReadServiceUnavailable(RuntimeError):
    pass


class UnavailableClientReadService:
    def list(self, *args, **kwargs) -> list[dict[str, Any]]:
        raise ClientReadServiceUnavailable("authoritative client repository is not configured")

    def get(self, *args, **kwargs) -> ClientDetail | None:
        raise ClientReadServiceUnavailable("authoritative client repository is not configured")
