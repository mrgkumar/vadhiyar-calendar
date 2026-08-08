from __future__ import annotations

import calendar
from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import BaseModel, Field, model_validator

from app.auth.models import ApplicationUser
from app.models.enums import ImportantDateMode, Role
from app.repositories.transactional import MutationRequest, TransactionalInMemorySheetsRepository
from app.services.clients import ClientNotFoundError, ClientReadService


class ImportantDateCreate(BaseModel):
    label: str = Field(min_length=1)
    date_mode: ImportantDateMode
    gregorian_month: int = Field(ge=1, le=12)
    gregorian_day: int = Field(ge=1, le=31)
    linked_event_series_id: UUID | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def validate_calendar_date(self) -> "ImportantDateCreate":
        if self.gregorian_day > calendar.monthrange(2000, self.gregorian_month)[1]:
            raise ValueError("gregorian day is invalid for the selected month")
        return self


class ImportantDateResult(BaseModel):
    important_date_id: UUID
    version: int
    replayed: bool = False


class ImportantDateRepository(Protocol):
    def list_rows(self, sheet_name: str) -> list[dict[str, Any]]: ...

    def get_row(self, sheet: str, entity_id: UUID) -> dict[str, Any] | None: ...

    def apply(self, request: MutationRequest, *, now: datetime | None = None): ...


class ImportantDateService:
    def __init__(self, repository: ImportantDateRepository) -> None:
        self.repository = repository

    def list(self, user: ApplicationUser, client_id: UUID) -> list[dict[str, Any]]:
        self._require_visible_client(user, client_id)
        return [dict(row) for row in self.repository.list_rows("ClientImportantDates")
                if str(row.get("ClientID")) == str(client_id) and not row.get("DeletedAt")]

    def create(self, user: ApplicationUser, client_id: UUID, data: ImportantDateCreate, *, request_id: UUID,
               now: datetime | None = None) -> ImportantDateResult:
        if user.role is not Role.ADMIN:
            raise PermissionError("only administrators may mutate important dates")
        important_date_id = uuid5(NAMESPACE_URL, f"vadhiyar/important-date/{request_id}")
        existing = self.repository.get_row("ClientImportantDates", important_date_id)
        timestamp = (existing or {}).get("CreatedAt") or (now or datetime.now(UTC)).astimezone(UTC).isoformat()
        actor = str(user.user_id)
        request = MutationRequest(
            request_id=request_id, user_id=user.user_id, user_email=user.email,
            action="client-important-date.create", entity_type="ClientImportantDates",
            entity_id=important_date_id, operation="CREATE", record={
                "ClientImportantDateID": str(important_date_id), "ClientID": str(client_id), "Label": data.label,
                "DateMode": data.date_mode, "GregorianMonth": data.gregorian_month, "GregorianDay": data.gregorian_day,
                "LinkedEventSeriesID": str(data.linked_event_series_id) if data.linked_event_series_id else None,
                "Notes": data.notes, "RecordState": "ACTIVE", "Version": 1, "CreatedAt": timestamp,
                "CreatedBy": actor, "UpdatedAt": timestamp, "UpdatedBy": actor, "DeletedAt": None,
            },
        )
        if self.repository.get_processed(request_id) is not None:
            result = self.repository.apply(request, now=now)
        else:
            self._require_client(client_id)
            result = self.repository.apply(request, now=now)
        return ImportantDateResult(important_date_id=important_date_id, version=result.version, replayed=result.replayed)

    def update(self, user: ApplicationUser, client_id: UUID, important_date_id: UUID, patch: dict[str, Any], *,
               expected_version: int, request_id: UUID, now: datetime | None = None) -> ImportantDateResult:
        if user.role is not Role.ADMIN:
            raise PermissionError("only administrators may mutate important dates")
        existing = self.repository.get_row("ClientImportantDates", important_date_id)
        if existing is None or existing.get("DeletedAt") or str(existing.get("ClientID")) != str(client_id):
            raise ClientNotFoundError(important_date_id)
        merged = dict(existing)
        merged.update(patch)
        validated = ImportantDateCreate(
            label=str(merged["Label"]), date_mode=ImportantDateMode(str(merged["DateMode"])),
            gregorian_month=int(merged["GregorianMonth"]), gregorian_day=int(merged["GregorianDay"]),
            linked_event_series_id=UUID(str(merged["LinkedEventSeriesID"])) if merged.get("LinkedEventSeriesID") else None,
            notes=merged.get("Notes"),
        )
        normalized = {
            "Label": validated.label, "DateMode": validated.date_mode.value,
            "GregorianMonth": validated.gregorian_month, "GregorianDay": validated.gregorian_day,
            "LinkedEventSeriesID": str(validated.linked_event_series_id) if validated.linked_event_series_id else None,
            "Notes": validated.notes,
        }
        result = self.repository.apply(MutationRequest(
            request_id=request_id, user_id=user.user_id, user_email=user.email,
            action="client-important-date.update", entity_type="ClientImportantDates", entity_id=important_date_id,
            operation="UPDATE", record=normalized, expected_version=expected_version,
        ), now=now)
        return ImportantDateResult(important_date_id=important_date_id, version=result.version, replayed=result.replayed)

    def archive(self, user: ApplicationUser, client_id: UUID, important_date_id: UUID, *, expected_version: int,
                request_id: UUID, now: datetime | None = None) -> ImportantDateResult:
        if user.role is not Role.ADMIN:
            raise PermissionError("only administrators may mutate important dates")
        existing = self.repository.get_row("ClientImportantDates", important_date_id)
        if existing is None or existing.get("DeletedAt") or str(existing.get("ClientID")) != str(client_id):
            raise ClientNotFoundError(important_date_id)
        result = self.repository.apply(MutationRequest(
            request_id=request_id, user_id=user.user_id, user_email=user.email,
            action="client-important-date.archive", entity_type="ClientImportantDates", entity_id=important_date_id,
            operation="DELETE", record={}, expected_version=expected_version,
        ), now=now)
        return ImportantDateResult(important_date_id=important_date_id, version=result.version, replayed=result.replayed)

    def _require_client(self, client_id: UUID) -> None:
        client = self.repository.get_row("Clients", client_id)
        if client is None or client.get("DeletedAt"):
            raise ClientNotFoundError(client_id)

    def _require_visible_client(self, user: ApplicationUser, client_id: UUID) -> None:
        if ClientReadService(self.repository).get(user, client_id) is None:
            raise ClientNotFoundError(client_id)


class ImportantDateServiceUnavailable(RuntimeError):
    pass


class UnavailableImportantDateService:
    def list(self, *args, **kwargs):
        raise ImportantDateServiceUnavailable("authoritative client repository is not configured")

    def create(self, *args, **kwargs):
        raise ImportantDateServiceUnavailable("authoritative client repository is not configured")

    def update(self, *args, **kwargs):
        raise ImportantDateServiceUnavailable("authoritative client repository is not configured")

    def archive(self, *args, **kwargs):
        raise ImportantDateServiceUnavailable("authoritative client repository is not configured")
