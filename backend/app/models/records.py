from __future__ import annotations

from datetime import date, datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.enums import (
    AssistantCoverageStatus, CalendarSyncStatus, ClientConfirmationStatus,
    AssignmentStatus, CalendarQueueOperation, ContactType, EventLifecycleStatus,
    EventReadinessStatus, ImportantDateMode, OccurrenceSource, OperationalConflictSeverity,
    OperationalConflictStatus, OperationalConflictType, Paksha, RecurrenceMode, RecordState,
    Role, SeriesHealthStatus, TaskRelatedEntityType, TaskStatus,
)


class RowModel(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="forbid", str_strip_whitespace=True)

    @model_validator(mode="before")
    @classmethod
    def normalize_blank_cells(cls, value: Any) -> Any:
        if isinstance(value, dict):
            return {key: (None if cell == "" else cell) for key, cell in value.items()}
        return value


class BookkeepingRow(RowModel):
    """Validated envelope for audit/idempotency rows with dynamic payload JSON."""
    model_config = ConfigDict(populate_by_name=True, extra="allow", str_strip_whitespace=True)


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
    panchangam_ritual_profile_json: dict[str, Any] = Field(default_factory=dict, alias="PanchangamRitualProfileJSON")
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


class UserRow(RowModel):
    user_id: UUID = Field(alias="UserID")
    google_subject: str = Field(alias="GoogleSubject")
    email: str = Field(alias="Email")
    display_name: str = Field(alias="DisplayName")
    role: Role = Field(alias="Role")
    colleague_id: UUID | None = Field(default=None, alias="ColleagueID")
    active: bool = Field(alias="Active")
    authorization_version: int = Field(alias="AuthorizationVersion")
    last_login_at: datetime | None = Field(default=None, alias="LastLoginAt")
    version: int = Field(alias="Version")
    created_at: datetime | None = Field(default=None, alias="CreatedAt")
    created_by: str | None = Field(default=None, alias="CreatedBy")
    updated_at: datetime | None = Field(default=None, alias="UpdatedAt")
    updated_by: str | None = Field(default=None, alias="UpdatedBy")
    deleted_at: datetime | None = Field(default=None, alias="DeletedAt")


class ColleagueRow(RowModel):
    colleague_id: UUID = Field(alias="ColleagueID")
    display_name: str = Field(alias="DisplayName")
    role_description: str | None = Field(default=None, alias="RoleDescription")
    seniority: str | None = Field(default=None, alias="Seniority")
    area: str | None = Field(default=None, alias="Area")
    notes: str | None = Field(default=None, alias="Notes")
    record_state: RecordState = Field(alias="RecordState")
    version: int = Field(alias="Version")
    created_at: datetime | None = Field(default=None, alias="CreatedAt")
    created_by: str | None = Field(default=None, alias="CreatedBy")
    updated_at: datetime | None = Field(default=None, alias="UpdatedAt")
    updated_by: str | None = Field(default=None, alias="UpdatedBy")
    deleted_at: datetime | None = Field(default=None, alias="DeletedAt")


class ColleagueContactRow(ClientContactRow):
    colleague_contact_id: UUID = Field(alias="ColleagueContactID")
    colleague_id: UUID = Field(alias="ColleagueID")
    client_contact_id: UUID | None = Field(default=None, alias="ClientContactID")
    client_id: UUID | None = Field(default=None, alias="ClientID")


class ClientImportantDateRow(RowModel):
    client_important_date_id: UUID = Field(alias="ClientImportantDateID")
    client_id: UUID = Field(alias="ClientID")
    label: str = Field(alias="Label")
    date_mode: ImportantDateMode = Field(alias="DateMode")
    gregorian_month: int = Field(alias="GregorianMonth")
    gregorian_day: int = Field(alias="GregorianDay")
    linked_event_series_id: UUID | None = Field(default=None, alias="LinkedEventSeriesID")
    notes: str | None = Field(default=None, alias="Notes")
    record_state: RecordState = Field(alias="RecordState")
    version: int = Field(alias="Version")
    created_at: datetime | None = Field(default=None, alias="CreatedAt")
    created_by: str | None = Field(default=None, alias="CreatedBy")
    updated_at: datetime | None = Field(default=None, alias="UpdatedAt")
    updated_by: str | None = Field(default=None, alias="UpdatedBy")
    deleted_at: datetime | None = Field(default=None, alias="DeletedAt")


class EventTypeRow(RowModel):
    event_type_id: UUID = Field(alias="EventTypeID")
    name: str = Field(alias="Name")
    default_duration_minutes: int | None = Field(default=None, alias="DefaultDurationMinutes")
    default_preparation_note: str | None = Field(default=None, alias="DefaultPreparationNote")
    default_requirements: str | None = Field(default=None, alias="DefaultRequirements")
    record_state: RecordState = Field(alias="RecordState")
    sort_order: int = Field(alias="SortOrder")
    version: int = Field(alias="Version")
    created_at: datetime | None = Field(default=None, alias="CreatedAt")
    created_by: str | None = Field(default=None, alias="CreatedBy")
    updated_at: datetime | None = Field(default=None, alias="UpdatedAt")
    updated_by: str | None = Field(default=None, alias="UpdatedBy")
    deleted_at: datetime | None = Field(default=None, alias="DeletedAt")


class EventAssignmentRow(RowModel):
    assignment_id: UUID = Field(alias="AssignmentID")
    event_id: UUID = Field(alias="EventID")
    colleague_id: UUID = Field(alias="ColleagueID")
    assigned_role: str = Field(alias="AssignedRole")
    assignment_status: AssignmentStatus = Field(alias="AssignmentStatus")
    assistant_note: str | None = Field(default=None, alias="AssistantNote")
    assigned_at: datetime | None = Field(default=None, alias="AssignedAt")
    responded_at: datetime | None = Field(default=None, alias="RespondedAt")
    version: int = Field(alias="Version")
    created_at: datetime | None = Field(default=None, alias="CreatedAt")
    created_by: str | None = Field(default=None, alias="CreatedBy")
    updated_at: datetime | None = Field(default=None, alias="UpdatedAt")
    updated_by: str | None = Field(default=None, alias="UpdatedBy")
    deleted_at: datetime | None = Field(default=None, alias="DeletedAt")


class PanchangamDateRow(RowModel):
    panchangam_date_id: UUID = Field(alias="PanchangamDateID")
    gregorian_date: date = Field(alias="GregorianDate")
    timezone: str = Field(alias="Timezone")
    masa: str | None = Field(default=None, alias="Masa")
    paksha: Paksha | None = Field(default=None, alias="Paksha")
    tithi: str | None = Field(default=None, alias="Tithi")
    nakshatra: str | None = Field(default=None, alias="Nakshatra")
    is_amavasya: bool = Field(alias="IsAmavasya")
    source_label: str = Field(alias="SourceLabel")
    source_version: str = Field(alias="SourceVersion")
    verified: bool = Field(alias="Verified")
    durmuhurtham_json: dict[str, Any] = Field(default_factory=dict, alias="DurmuhurthamJSON")
    varjyam_json: dict[str, Any] = Field(default_factory=dict, alias="VarjyamJSON")
    abhijit_json: dict[str, Any] = Field(default_factory=dict, alias="AbhijitJSON")
    imported_at: datetime | None = Field(default=None, alias="ImportedAt")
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


class EventSeriesRow(RowModel):
    event_series_id: UUID = Field(alias="EventSeriesID")
    client_id: UUID = Field(alias="ClientID")
    event_type_id: UUID | None = Field(default=None, alias="EventTypeID")
    title: str = Field(alias="Title")
    recurrence_mode: RecurrenceMode = Field(alias="RecurrenceMode")
    recurrence_config_json: dict[str, Any] = Field(alias="RecurrenceConfigJSON")
    start_date: date = Field(alias="StartDate")
    end_date: date | None = Field(default=None, alias="EndDate")
    generation_horizon_date: date | None = Field(default=None, alias="GenerationHorizonDate")
    default_start_time: str = Field(alias="DefaultStartTime")
    default_duration_minutes: int | None = Field(default=None, alias="DefaultDurationMinutes")
    default_location: str | None = Field(default=None, alias="DefaultLocation")
    default_maps_url: str | None = Field(default=None, alias="DefaultMapsURL")
    default_requirements: str | None = Field(default=None, alias="DefaultRequirements")
    default_coverage_required: bool = Field(alias="DefaultCoverageRequired")
    series_health_status: SeriesHealthStatus = Field(alias="SeriesHealthStatus")
    series_health_reason_json: list[dict[str, Any]] = Field(alias="SeriesHealthReasonJSON")
    last_generated_at: datetime | None = Field(default=None, alias="LastGeneratedAt")
    last_calculated_at: datetime | None = Field(default=None, alias="LastCalculatedAt")
    record_state: RecordState = Field(alias="RecordState")
    version: int = Field(alias="Version")
    created_at: datetime | None = Field(default=None, alias="CreatedAt")
    created_by: str | None = Field(default=None, alias="CreatedBy")
    updated_at: datetime | None = Field(default=None, alias="UpdatedAt")
    updated_by: str | None = Field(default=None, alias="UpdatedBy")
    deleted_at: datetime | None = Field(default=None, alias="DeletedAt")

    @field_validator("recurrence_config_json", "series_health_reason_json", mode="before")
    @classmethod
    def decode_json(cls, value: Any) -> Any:
        if isinstance(value, str):
            import json
            return json.loads(value)
        return value


class ConflictRuleRow(RowModel):
    rule_id: UUID = Field(alias="RuleID")
    name: str = Field(alias="Name")
    conflict_type: OperationalConflictType = Field(alias="ConflictType")
    enabled: bool = Field(alias="Enabled")
    threshold_minutes: int = Field(alias="ThresholdMinutes")
    config_json: dict[str, Any] = Field(alias="ConfigJSON")
    sort_order: int = Field(alias="SortOrder")
    version: int = Field(alias="Version")
    created_at: datetime | None = Field(default=None, alias="CreatedAt")
    created_by: str | None = Field(default=None, alias="CreatedBy")
    updated_at: datetime | None = Field(default=None, alias="UpdatedAt")
    updated_by: str | None = Field(default=None, alias="UpdatedBy")
    deleted_at: datetime | None = Field(default=None, alias="DeletedAt")

    @field_validator("config_json", mode="before")
    @classmethod
    def decode_config(cls, value: Any) -> Any:
        if isinstance(value, str):
            import json
            return json.loads(value)
        return value


class DetectedConflictRow(RowModel):
    conflict_id: UUID = Field(alias="ConflictID")
    event_id: UUID = Field(alias="EventID")
    related_event_id: UUID | None = Field(default=None, alias="RelatedEventID")
    colleague_id: UUID | None = Field(default=None, alias="ColleagueID")
    conflict_type: OperationalConflictType = Field(alias="ConflictType")
    severity: OperationalConflictSeverity = Field(alias="Severity")
    reason_code: str = Field(alias="ReasonCode")
    reason_text: str = Field(alias="ReasonText")
    suggested_action: str = Field(alias="SuggestedAction")
    conflict_status: OperationalConflictStatus = Field(alias="ConflictStatus")
    detected_at: datetime = Field(alias="DetectedAt")
    last_calculated_at: datetime = Field(alias="LastCalculatedAt")
    rule_id: UUID = Field(alias="RuleID")
    rule_version: int = Field(alias="RuleVersion")
    resolved_at: datetime | None = Field(default=None, alias="ResolvedAt")
    resolved_by: UUID | None = Field(default=None, alias="ResolvedBy")
    version: int = Field(alias="Version")
    created_at: datetime | None = Field(default=None, alias="CreatedAt")
    created_by: str | None = Field(default=None, alias="CreatedBy")
    updated_at: datetime | None = Field(default=None, alias="UpdatedAt")
    updated_by: str | None = Field(default=None, alias="UpdatedBy")
    deleted_at: datetime | None = Field(default=None, alias="DeletedAt")


class CalendarSyncQueueRow(RowModel):
    queue_id: UUID = Field(alias="QueueID")
    event_id: UUID = Field(alias="EventID")
    operation: CalendarQueueOperation = Field(alias="Operation")
    status: CalendarSyncStatus = Field(alias="Status")
    attempt_count: int = Field(alias="AttemptCount")
    next_attempt_at: datetime | None = Field(default=None, alias="NextAttemptAt")
    last_attempt_at: datetime | None = Field(default=None, alias="LastAttemptAt")
    last_error_code: str | None = Field(default=None, alias="LastErrorCode")
    last_error_message: str | None = Field(default=None, alias="LastErrorMessage")
    version: int = Field(alias="Version")
    created_at: datetime | None = Field(default=None, alias="CreatedAt")
    created_by: str | None = Field(default=None, alias="CreatedBy")
    updated_at: datetime | None = Field(default=None, alias="UpdatedAt")
    updated_by: str | None = Field(default=None, alias="UpdatedBy")
    deleted_at: datetime | None = Field(default=None, alias="DeletedAt")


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
