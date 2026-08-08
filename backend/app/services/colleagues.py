from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import BaseModel, Field

from app.auth.models import ApplicationUser
from app.authorization.policy import is_admin
from app.domain.entities import ContactInput
from app.models.enums import ContactType, RecordState, Role
from app.repositories.transactional import MutationRequest, TransactionalInMemorySheetsRepository


class ColleagueCreate(BaseModel):
    display_name: str = Field(min_length=1)
    role_description: str | None = None
    seniority: str | None = None
    area: str | None = None
    notes: str | None = None
    record_state: RecordState


class ColleagueMutationResult(BaseModel):
    colleague_id: UUID
    version: int
    replayed: bool = False


class ColleagueContactResult(BaseModel):
    contact_id: UUID
    version: int
    replayed: bool = False


class ColleagueDetail(BaseModel):
    colleague: dict[str, Any]
    contacts: list[dict[str, Any]]


class ColleagueRepository(Protocol):
    def list_rows(self, sheet_name: str) -> list[dict[str, Any]]: ...

    def get_row(self, sheet: str, entity_id: UUID) -> dict[str, Any] | None: ...

    def apply(self, request: MutationRequest, *, now: datetime | None = None): ...


class ColleagueNotFoundError(KeyError):
    pass


class ColleagueReadService:
    def __init__(self, repository: ColleagueRepository) -> None:
        self.repository = repository

    def list(self, user: ApplicationUser) -> list[dict[str, Any]]:
        rows = [row for row in self.repository.list_rows("Colleagues") if not row.get("DeletedAt")]
        if not is_admin(user):
            rows = [row for row in rows if str(row.get("ColleagueID")) == str(user.colleague_id)]
        return [self._project(user, row) for row in rows]

    def get(self, user: ApplicationUser, colleague_id: UUID) -> ColleagueDetail | None:
        row = self.repository.get_row("Colleagues", colleague_id)
        if row is None or row.get("DeletedAt"):
            return None
        if not is_admin(user) and str(colleague_id) != str(user.colleague_id):
            return None
        contacts = [dict(contact) for contact in self.repository.list_rows("ColleagueContacts")
                    if str(contact.get("ColleagueID")) == str(colleague_id) and not contact.get("DeletedAt")]
        return ColleagueDetail(colleague=self._project(user, row), contacts=contacts)

    @staticmethod
    def _project(user: ApplicationUser, row: dict[str, Any]) -> dict[str, Any]:
        visible = dict(row)
        if not is_admin(user):
            visible.pop("Notes", None)
        return visible


class ColleagueMutationService:
    def __init__(self, repository: TransactionalInMemorySheetsRepository) -> None:
        self.repository = repository

    def create(self, user: ApplicationUser, data: ColleagueCreate, *, request_id: UUID,
               now: datetime | None = None) -> ColleagueMutationResult:
        self._require_admin(user)
        colleague_id = uuid5(NAMESPACE_URL, f"vadhiyar/colleague/{request_id}")
        existing = self.repository.get_row("Colleagues", colleague_id)
        timestamp = (existing or {}).get("CreatedAt") or (now or datetime.now(UTC)).astimezone(UTC).isoformat()
        result = self.repository.apply(MutationRequest(
            request_id=request_id, user_id=user.user_id, user_email=user.email,
            action="colleague.create", entity_type="Colleagues", entity_id=colleague_id,
            operation="CREATE", record={
                "ColleagueID": str(colleague_id), "DisplayName": data.display_name,
                "RoleDescription": data.role_description, "Seniority": data.seniority, "Area": data.area,
                "Notes": data.notes, "RecordState": data.record_state.value, "Version": 1,
                "CreatedAt": timestamp, "CreatedBy": str(user.user_id), "UpdatedAt": timestamp,
                "UpdatedBy": str(user.user_id), "DeletedAt": None,
            },
        ), now=now)
        return ColleagueMutationResult(colleague_id=colleague_id, version=result.version, replayed=result.replayed)

    def update(self, user: ApplicationUser, colleague_id: UUID, patch: dict[str, Any], *, expected_version: int,
               request_id: UUID, now: datetime | None = None) -> ColleagueMutationResult:
        self._require_admin(user)
        existing = self.repository.get_row("Colleagues", colleague_id)
        if existing is None or existing.get("DeletedAt"):
            raise ColleagueNotFoundError(colleague_id)
        result = self.repository.apply(MutationRequest(
            request_id=request_id, user_id=user.user_id, user_email=user.email,
            action="colleague.update", entity_type="Colleagues", entity_id=colleague_id,
            operation="UPDATE", record=patch, expected_version=expected_version,
        ), now=now)
        return ColleagueMutationResult(colleague_id=colleague_id, version=result.version, replayed=result.replayed)

    @staticmethod
    def _require_admin(user: ApplicationUser) -> None:
        if not is_admin(user):
            raise PermissionError("only administrators may mutate colleagues")


class ColleagueContactService:
    def __init__(self, repository: TransactionalInMemorySheetsRepository) -> None:
        self.repository = repository

    def list(self, user: ApplicationUser, colleague_id: UUID) -> list[dict[str, Any]]:
        self._require_visible_colleague(user, colleague_id)
        return [dict(row) for row in self.repository.list_rows("ColleagueContacts")
                if str(row.get("ColleagueID")) == str(colleague_id) and not row.get("DeletedAt")]

    def create(self, user: ApplicationUser, colleague_id: UUID, contact: ContactInput, *, request_id: UUID,
               now: datetime | None = None):
        self._require_admin(user)
        contact_id = uuid5(NAMESPACE_URL, f"vadhiyar/colleague-contact/{request_id}")
        existing = self.repository.get_row("ColleagueContacts", contact_id)
        timestamp = (existing or {}).get("CreatedAt") or (now or datetime.now(UTC)).astimezone(UTC).isoformat()
        request = MutationRequest(
            request_id=request_id, user_id=user.user_id, user_email=user.email,
            action="colleague-contact.create", entity_type="ColleagueContacts", entity_id=contact_id,
            operation="CREATE", record={
                "ColleagueContactID": str(contact_id), "ColleagueID": str(colleague_id), "ContactType": contact.contact_type.value,
                "Label": contact.label, "ContactValue": contact.contact_value, "NormalizedValue": contact.contact_value,
                "IsPrimary": contact.is_primary, "WhatsAppEnabled": contact.whatsapp_enabled, "RecordState": "ACTIVE",
                "Version": 1, "CreatedAt": timestamp, "CreatedBy": str(user.user_id), "UpdatedAt": timestamp,
                "UpdatedBy": str(user.user_id), "DeletedAt": None,
            },
        )
        if self.repository.get_processed(request_id) is not None:
            result = self.repository.apply(request, now=now)
        else:
            self._require_colleague(colleague_id)
            active = [row for row in self.repository.list_rows("ColleagueContacts")
                      if str(row.get("ColleagueID")) == str(colleague_id) and not row.get("DeletedAt")]
            if contact.contact_type is ContactType.PHONE and any(row.get("NormalizedValue") == contact.contact_value for row in active):
                raise ValueError("duplicate phone contact is not allowed")
            if contact.is_primary and any(_as_bool(row.get("IsPrimary")) for row in active):
                raise ValueError("only one primary contact is allowed")
            result = self.repository.apply(request, now=now)
        return ColleagueContactResult(contact_id=contact_id, version=result.version, replayed=result.replayed)

    def update(self, user: ApplicationUser, colleague_id: UUID, contact_id: UUID, patch: dict[str, Any], *,
               expected_version: int, request_id: UUID, now: datetime | None = None) -> ColleagueContactResult:
        self._require_admin(user)
        existing = self.repository.get_row("ColleagueContacts", contact_id)
        if existing is None or existing.get("DeletedAt") or str(existing.get("ColleagueID")) != str(colleague_id):
            raise ColleagueNotFoundError(contact_id)
        merged = dict(existing)
        merged.update(patch)
        contact = ContactInput(
            contact_type=ContactType(str(merged["ContactType"])), contact_value=str(merged["ContactValue"]),
            label=merged.get("Label"), is_primary=_as_bool(merged.get("IsPrimary")),
            whatsapp_enabled=_as_bool(merged.get("WhatsAppEnabled")),
        )
        if self.repository.get_processed(request_id) is None:
            self._validate_contact(colleague_id, contact, exclude_id=contact_id)
        normalized_patch = dict(patch)
        normalized_patch.update({
            "ContactType": contact.contact_type.value,
            "ContactValue": contact.contact_value,
            "NormalizedValue": contact.contact_value,
        })
        result = self.repository.apply(MutationRequest(
            request_id=request_id, user_id=user.user_id, user_email=user.email,
            action="colleague-contact.update", entity_type="ColleagueContacts", entity_id=contact_id,
            operation="UPDATE", record=normalized_patch, expected_version=expected_version,
        ), now=now)
        return ColleagueContactResult(contact_id=contact_id, version=result.version, replayed=result.replayed)

    def archive(self, user: ApplicationUser, colleague_id: UUID, contact_id: UUID, *, expected_version: int,
                request_id: UUID, now: datetime | None = None) -> ColleagueContactResult:
        self._require_admin(user)
        existing = self.repository.get_row("ColleagueContacts", contact_id)
        if existing is None or existing.get("DeletedAt") or str(existing.get("ColleagueID")) != str(colleague_id):
            raise ColleagueNotFoundError(contact_id)
        result = self.repository.apply(MutationRequest(
            request_id=request_id, user_id=user.user_id, user_email=user.email,
            action="colleague-contact.archive", entity_type="ColleagueContacts", entity_id=contact_id,
            operation="DELETE", record={}, expected_version=expected_version,
        ), now=now)
        return ColleagueContactResult(contact_id=contact_id, version=result.version, replayed=result.replayed)

    def _validate_contact(self, colleague_id: UUID, contact: ContactInput, *, exclude_id: UUID | None) -> None:
        active = [row for row in self.repository.list_rows("ColleagueContacts")
                  if str(row.get("ColleagueID")) == str(colleague_id)
                  and not row.get("DeletedAt") and str(row.get("ColleagueContactID")) != str(exclude_id)]
        if contact.contact_type is ContactType.PHONE and any(row.get("NormalizedValue") == contact.contact_value for row in active):
            raise ValueError("duplicate phone contact is not allowed")
        if contact.is_primary and any(_as_bool(row.get("IsPrimary")) for row in active):
            raise ValueError("only one primary contact is allowed")

    def _require_colleague(self, colleague_id: UUID) -> None:
        row = self.repository.get_row("Colleagues", colleague_id)
        if row is None or row.get("DeletedAt"):
            raise ColleagueNotFoundError(colleague_id)

    def _require_visible_colleague(self, user: ApplicationUser, colleague_id: UUID) -> None:
        self._require_colleague(colleague_id)
        if not is_admin(user) and str(colleague_id) != str(user.colleague_id):
            raise ColleagueNotFoundError(colleague_id)

    @staticmethod
    def _require_admin(user: ApplicationUser) -> None:
        if not is_admin(user):
            raise PermissionError("only administrators may mutate colleague contacts")


class ColleagueServiceUnavailable(RuntimeError):
    pass


class UnavailableColleagueService:
    def list(self, *args, **kwargs): raise ColleagueServiceUnavailable("authoritative colleague repository is not configured")
    def get(self, *args, **kwargs): raise ColleagueServiceUnavailable("authoritative colleague repository is not configured")
    def create(self, *args, **kwargs): raise ColleagueServiceUnavailable("authoritative colleague repository is not configured")
    def update(self, *args, **kwargs): raise ColleagueServiceUnavailable("authoritative colleague repository is not configured")


class UnavailableColleagueContactService:
    def list(self, *args, **kwargs): raise ColleagueServiceUnavailable("authoritative colleague repository is not configured")
    def create(self, *args, **kwargs): raise ColleagueServiceUnavailable("authoritative colleague repository is not configured")
    def update(self, *args, **kwargs): raise ColleagueServiceUnavailable("authoritative colleague repository is not configured")
    def archive(self, *args, **kwargs): raise ColleagueServiceUnavailable("authoritative colleague repository is not configured")


def _as_bool(value: Any) -> bool:
    return value is True or str(value).strip().upper() in {"TRUE", "1", "YES"}
