from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from app.domain.ritual_profile import RitualProfile
from app.models.enums import (
    AssistantCoverageStatus, AssignmentStatus, ClientConfirmationStatus,
    ContactType, EventLifecycleStatus, EventReadinessStatus,
    OperationalConflictSeverity, OperationalConflictStatus, OperationalConflictType,
    RecordState, TaskRelatedEntityType, TaskStatus,
)


def normalize_phone(value: str) -> str:
    compact = re.sub(r"[\s().-]", "", value)
    if compact.startswith("00"):
        compact = "+" + compact[2:]
    if compact.startswith("+"):
        digits = compact[1:]
    else:
        digits = compact
    if not digits.isdigit() or not 7 <= len(digits) <= 15:
        raise ValueError("phone must contain 7-15 digits")
    return "+" + digits


class ContactInput(BaseModel):
    contact_type: ContactType
    contact_value: str = Field(min_length=1)
    label: str | None = None
    is_primary: bool = False
    whatsapp_enabled: bool = False

    @model_validator(mode="after")
    def normalize(self) -> "ContactInput":
        if self.contact_type is ContactType.PHONE:
            self.contact_value = normalize_phone(self.contact_value)
        return self


class ClientFields(BaseModel):
    display_name: str | None = None
    family_name: str | None = None
    preferred_language: str | None = None
    preferred_contact_method: str | None = None
    address_line: str | None = None
    locality: str | None = None
    city: str | None = None
    postal_code: str | None = None
    maps_url: str | None = None
    general_notes: str | None = None
    panchangam_ritual_profile: RitualProfile | None = Field(default=None, alias="panchangamRitualProfile")
    record_state: RecordState


class ClientCreateInput(ClientFields):
    contacts: list[ContactInput] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_required_identity(self) -> "ClientCreateInput":
        if not (self.display_name or self.family_name):
            raise ValueError("display_name or family_name is required")
        phone_contacts = [contact for contact in self.contacts if contact.contact_type is ContactType.PHONE]
        if not phone_contacts:
            raise ValueError("at least one usable phone contact is required")
        if sum(contact.is_primary for contact in self.contacts) > 1:
            raise ValueError("only one primary contact is allowed")
        if len({contact.contact_value for contact in self.contacts if contact.contact_type is ContactType.PHONE}) != len(phone_contacts):
            raise ValueError("duplicate phone contacts are not allowed")
        return self


class AssignmentState(BaseModel):
    assignment_id: UUID
    colleague_id: UUID
    status: AssignmentStatus
    assigned_role: str


class TaskState(BaseModel):
    task_id: UUID
    related_entity_type: TaskRelatedEntityType
    related_entity_id: UUID | None = None
    title: str = Field(min_length=1)
    due_at_utc: datetime | None = None
    task_status: TaskStatus
    is_blocking: bool = False

    @model_validator(mode="after")
    def validate_target(self) -> "TaskState":
        if self.related_entity_type is TaskRelatedEntityType.NONE and self.related_entity_id is not None:
            raise ValueError("NONE tasks cannot have a related entity")
        if self.related_entity_type is not TaskRelatedEntityType.NONE and self.related_entity_id is None:
            raise ValueError("related entity ID is required for linked tasks")
        return self


class OperationalRisk(BaseModel):
    conflict_id: UUID
    conflict_type: OperationalConflictType
    severity: OperationalConflictSeverity
    reason_code: str
    reason_text: str = Field(min_length=1)
    suggested_action: str = Field(min_length=1)
    status: OperationalConflictStatus = OperationalConflictStatus.OPEN


class CeremonyState(BaseModel):
    lifecycle_status: EventLifecycleStatus
    client_confirmation_status: ClientConfirmationStatus
    start_datetime_utc: datetime
    end_datetime_utc: datetime | None = None
    location: str | None = None
    location_pending: bool = False
    coverage_required: bool = False
    calendar_projection_required: bool = False
    assignments: list[AssignmentState] = Field(default_factory=list)
    tasks: list[TaskState] = Field(default_factory=list)
    operational_risks: list[OperationalRisk] = Field(default_factory=list)
    version: int = Field(default=1, ge=1)


class ReadinessReason(BaseModel):
    code: str
    explanation: str


class CoverageResult(BaseModel):
    status: AssistantCoverageStatus
    reasons: list[ReadinessReason] = Field(default_factory=list)


class ReadinessResult(BaseModel):
    status: EventReadinessStatus
    reasons: list[ReadinessReason] = Field(default_factory=list)

    @model_validator(mode="after")
    def non_ready_is_explainable(self) -> "ReadinessResult":
        if self.status is not EventReadinessStatus.READY and not self.reasons:
            raise ValueError("every non-ready state requires at least one reason")
        return self


class MaterialChangeResult(BaseModel):
    version: int
    client_confirmation_status: ClientConfirmationStatus
    calendar_projection_required: bool
    follow_up_suggested: bool
    changed_fields: set[str]


MATERIAL_EVENT_FIELDS = {"start_datetime_utc", "end_datetime_utc", "timezone", "location", "event_type_id", "coverage_required"}
