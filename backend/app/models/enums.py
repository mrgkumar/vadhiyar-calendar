from __future__ import annotations

import json
from enum import StrEnum
from pathlib import Path
from typing import TypeVar

E = TypeVar("E", bound=type[StrEnum])
CONTRACT_PATH = Path(__file__).resolve().parents[3] / "contracts" / "enums.json"
CONTRACT_ENUMS: dict[str, list[str]] = json.loads(CONTRACT_PATH.read_text())


def contract_enum(class_name: str, contract_key: str) -> type[StrEnum]:
    return StrEnum(class_name, {value: value for value in CONTRACT_ENUMS[contract_key]})


Role = contract_enum("Role", "roles")
RecordState = contract_enum("RecordState", "recordStates")
EventLifecycleStatus = contract_enum("EventLifecycleStatus", "eventLifecycleStatuses")
ClientConfirmationStatus = contract_enum("ClientConfirmationStatus", "clientConfirmationStatuses")
AssignmentStatus = contract_enum("AssignmentStatus", "assignmentStatuses")
AssistantCoverageStatus = contract_enum("AssistantCoverageStatus", "assistantCoverageStatuses")
EventReadinessStatus = contract_enum("EventReadinessStatus", "eventReadinessStatuses")
TaskStatus = contract_enum("TaskStatus", "taskStatuses")
TaskRelatedEntityType = contract_enum("TaskRelatedEntityType", "taskRelatedEntityTypes")
OperationalConflictType = contract_enum("OperationalConflictType", "operationalConflictTypes")
OperationalConflictSeverity = contract_enum("OperationalConflictSeverity", "operationalConflictSeverities")
OperationalConflictStatus = contract_enum("OperationalConflictStatus", "operationalConflictStatuses")
SeriesHealthStatus = contract_enum("SeriesHealthStatus", "seriesHealthStatuses")
RecurrenceMode = contract_enum("RecurrenceMode", "recurrenceModes")
OccurrenceSource = contract_enum("OccurrenceSource", "occurrenceSources")
OutreachChannel = contract_enum("OutreachChannel", "outreachChannels")
SyncOperation = contract_enum("SyncOperation", "syncOperations")
CalendarSyncStatus = contract_enum("CalendarSyncStatus", "calendarSyncStatuses")
CalendarQueueOperation = contract_enum("CalendarQueueOperation", "calendarQueueOperations")
ContactType = contract_enum("ContactType", "contactTypes")
ImportantDateMode = contract_enum("ImportantDateMode", "importantDateModes")
IntakeStatus = contract_enum("IntakeStatus", "intakeStatuses")
IntakeRequestType = contract_enum("IntakeRequestType", "intakeRequestTypes")
Paksha = contract_enum("Paksha", "pakshaValues")
