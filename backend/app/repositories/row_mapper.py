from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from pydantic import BaseModel

from app.models.records import (
    BookkeepingRow, CalendarSyncQueueRow, ClientContactRow, ClientImportantDateRow, ClientRow,
    ColleagueContactRow, ColleagueRow, ConflictRuleRow, DetectedConflictRow, EventAssignmentRow,
    EventRow, EventSeriesRow, EventTypeRow, PanchangamDateRow, TaskRow, UserRow,
)

ModelT = TypeVar("ModelT", bound=BaseModel)

ROW_MODELS: dict[str, type[BaseModel]] = {
    "SystemState": BookkeepingRow,
    "Users": UserRow,
    "Clients": ClientRow,
    "ClientContacts": ClientContactRow,
    "ClientImportantDates": ClientImportantDateRow,
    "Colleagues": ColleagueRow,
    "ColleagueContacts": ColleagueContactRow,
    "EventTypes": EventTypeRow,
    "EventSeries": EventSeriesRow,
    "PanchangamDates": PanchangamDateRow,
    "Events": EventRow,
    "EventAssignments": EventAssignmentRow,
    "Tasks": TaskRow,
    "ConflictRules": ConflictRuleRow,
    "DetectedConflicts": DetectedConflictRow,
    "OutreachLog": BookkeepingRow,
    "IntakeRequests": BookkeepingRow,
    "SyncChanges": BookkeepingRow,
    "ProcessedRequests": BookkeepingRow,
    "CalendarSyncQueue": CalendarSyncQueueRow,
    "AuditLog": BookkeepingRow,
}


class RowMapper:
    def parse(self, sheet_name: str, row: Mapping[str, Any]) -> BaseModel:
        try:
            model = ROW_MODELS[sheet_name]
        except KeyError as error:
            raise ValueError(f"no typed row model registered for {sheet_name}") from error
        return model.model_validate(dict(row))

    def parse_many(self, sheet_name: str, rows: list[Mapping[str, Any]]) -> list[BaseModel]:
        return [self.parse(sheet_name, row) for row in rows]
