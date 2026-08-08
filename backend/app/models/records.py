from __future__ import annotations

from datetime import date, datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.enums import (
    AssistantCoverageStatus, CalendarSyncStatus, ClientConfirmationStatus,
    ContactType, EventLifecycleStatus, EventReadinessStatus, OccurrenceSource,
    RecordState, TaskRelatedEntityType, TaskStatus,
)


class RowModel(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="forbid", str_strip_whitespace=True)

    @model_validator(mode="before")
    @classmethod
    def normalize_blank_cells(cls, value: Any) -> Any:
        if isinstance(value, dict):
            return {key: (None if cell == "" else cell) for key, cell in value.items()}
        return value


class ClientRow(RowModel):
    client_id: UUID = Field(alias="ClientID")
    display_name: str | None = Field(default=None, alias="DisplayName")
    family_name: str | None = Field(default=None, alias="FamilyName")
    preferred_language: str | None = Field(default=None, alias="PreferredLanguage")
    preferred_contact_method: str | None = Field(default=None, alias="PreferredContactMethod")
    address_line: str | None = Field(default=None, alias="AddressLine")
    locality: str | None = Field(default=None, alias="Locality")
    city: str | None = Field(default=None, alias="City")
    postal_code: str | None = Field(default=None, alias="PostalCode")
    maps_url: str | None = Field(default=None, alias="MapsURL")
    general_notes: str | None = Field(default=None, alias="GeneralNotes")
    record_state: RecordState = Field(alias="RecordState")
    version: int = Field(alias="Version")
    created_at: datetime | None = Field(default=None, alias="CreatedAt")
    created_by: str | None = Field(default=None, alias="CreatedBy")
    updated_at: datetime | None = Field(default=None, alias="UpdatedAt")
    updated_by: str | None = Field(default=None, alias="UpdatedBy")
    deleted_at: datetime | None = Field(default=None, alias="DeletedAt")


class ClientContactRow(RowModel):
    client_contact_id: UUID = Field(alias="ClientContactID")
    client_id: UUID = Field(alias="ClientID")
    contact_type: ContactType = Field(alias="ContactType")
    label: str | None = Field(default=None, alias="Label")
    contact_value: str = Field(alias="ContactValue")
    normalized_value: str | None = Field(default=None, alias="NormalizedValue")
    is_primary: bool = Field(alias="IsPrimary")
    whatsapp_enabled: bool = Field(alias="WhatsAppEnabled")
    record_state: RecordState = Field(alias="RecordState")
    version: int = Field(alias="Version")
    created_at: datetime | None = Field(default=None, alias="CreatedAt")
    created_by: str | None = Field(default=None, alias="CreatedBy")
    updated_at: datetime | None = Field(default=None, alias="UpdatedAt")
    updated_by: str | None = Field(default=None, alias="UpdatedBy")
    deleted_at: datetime | None = Field(default=None, alias="DeletedAt")


class EventRow(RowModel):
    event_id: UUID = Field(alias="EventID")
    event_series_id: UUID | None = Field(default=None, alias="EventSeriesID")
    occurrence_key: str | None = Field(default=None, alias="OccurrenceKey")
    occurrence_source: OccurrenceSource = Field(alias="OccurrenceSource")
    occurrence_override: bool = Field(alias="OccurrenceOverride")
    generated_from_series_version: int | None = Field(default=None, alias="GeneratedFromSeriesVersion")
    client_id: UUID = Field(alias="ClientID")
    event_type_id: UUID | None = Field(default=None, alias="EventTypeID")
    title: str = Field(alias="Title")
    start_datetime_utc: datetime = Field(alias="StartDateTimeUTC")
    end_datetime_utc: datetime | None = Field(default=None, alias="EndDateTimeUTC")
    timezone: str = Field(alias="Timezone")
    location: str | None = Field(default=None, alias="Location")
    location_pending: bool = Field(alias="LocationPending")
    maps_url: str | None = Field(default=None, alias="MapsURL")
    lifecycle_status: EventLifecycleStatus = Field(alias="LifecycleStatus")
    client_confirmation_status: ClientConfirmationStatus = Field(alias="ClientConfirmationStatus")
    assistant_coverage_status: AssistantCoverageStatus = Field(alias="AssistantCoverageStatus")
    coverage_required: bool = Field(alias="CoverageRequired")
    readiness_status: EventReadinessStatus = Field(alias="ReadinessStatus")
    readiness_reason_json: list[dict[str, Any]] = Field(alias="ReadinessReasonJSON")
    last_operational_calculated_at: datetime | None = Field(default=None, alias="LastOperationalCalculatedAt")
    requirements: str | None = Field(default=None, alias="Requirements")
    assistant_visible_notes: str | None = Field(default=None, alias="AssistantVisibleNotes")
    internal_notes: str | None = Field(default=None, alias="InternalNotes")
    calendar_projection_required: bool = Field(alias="CalendarProjectionRequired")
    calendar_event_id: str | None = Field(default=None, alias="CalendarEventID")
    calendar_sync_status: CalendarSyncStatus = Field(alias="CalendarSyncStatus")
    record_state: RecordState = Field(alias="RecordState")
    version: int = Field(alias="Version")
    created_at: datetime | None = Field(default=None, alias="CreatedAt")
    created_by: str | None = Field(default=None, alias="CreatedBy")
    updated_at: datetime | None = Field(default=None, alias="UpdatedAt")
    updated_by: str | None = Field(default=None, alias="UpdatedBy")
    deleted_at: datetime | None = Field(default=None, alias="DeletedAt")

    @field_validator("readiness_reason_json", mode="before")
    @classmethod
    def decode_reasons(cls, value: Any) -> Any:
        if isinstance(value, str):
            import json
            return json.loads(value)
        return value


class TaskRow(RowModel):
    task_id: UUID = Field(alias="TaskID")
    related_entity_type: TaskRelatedEntityType = Field(alias="RelatedEntityType")
    related_entity_id: UUID | None = Field(default=None, alias="RelatedEntityID")
    title: str = Field(alias="Title")
    due_at_utc: datetime | None = Field(default=None, alias="DueAtUTC")
    timezone: str | None = Field(default=None, alias="Timezone")
    assigned_user_id: UUID | None = Field(default=None, alias="AssignedUserID")
    task_status: TaskStatus = Field(alias="TaskStatus")
    is_blocking: bool = Field(alias="IsBlocking")
    waiting_on: str | None = Field(default=None, alias="WaitingOn")
    note: str | None = Field(default=None, alias="Note")
    version: int = Field(alias="Version")
    created_at: datetime | None = Field(default=None, alias="CreatedAt")
    created_by: str | None = Field(default=None, alias="CreatedBy")
    updated_at: datetime | None = Field(default=None, alias="UpdatedAt")
    updated_by: str | None = Field(default=None, alias="UpdatedBy")
    deleted_at: datetime | None = Field(default=None, alias="DeletedAt")
