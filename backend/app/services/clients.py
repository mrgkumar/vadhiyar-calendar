from __future__ import annotations

from datetime import UTC, datetime
from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

from pydantic import BaseModel

from app.domain.entities import ClientCreateInput
from app.repositories.transactional import MutationRequest, MutationResult, TransactionalInMemorySheetsRepository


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


class ClientServiceUnavailable(RuntimeError):
    pass


class UnavailableClientCreationService:
    def create(self, *args, **kwargs) -> ClientCreationResult:
        raise ClientServiceUnavailable("authoritative client repository is not configured")
