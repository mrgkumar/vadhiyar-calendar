from __future__ import annotations

import json
from typing import Any, Protocol
from uuid import UUID

from pydantic import BaseModel, Field

from app.auth.models import ApplicationUser
from app.authorization.policy import project_assignment, project_client, project_conflict, project_event, project_intake, project_task
from app.models.enums import Role, SyncOperation


class SyncRepository(Protocol):
    def list_rows(self, sheet_name: str) -> list[dict[str, Any]]: ...

    def list_changes(self, after_sequence: int = 0) -> list[dict[str, Any]]: ...


class SyncIntegrationUnavailable(RuntimeError):
    """The configured authoritative repository is not available."""


class SyncRecord(BaseModel):
    entity_type: str
    entity_id: UUID
    operation: SyncOperation
    payload: dict[str, Any] | None = None
    record_version: int = Field(ge=0)
    detail_version: int = Field(ge=0)


class BootstrapDataset(BaseModel):
    environment: str
    dataset_generation: str
    cursor: int = Field(ge=0)
    records: dict[str, list[dict[str, Any]]]


class DeltaPage(BaseModel):
    cursor: int = Field(ge=0)
    next_cursor: int = Field(ge=0)
    dataset_generation: str
    has_more: bool
    changes: list[SyncRecord]


class AuthorizedSyncService:
    """Build role-scoped bootstrap/delta payloads from repository records."""

    _ASSISTANT_HIDDEN_ENTITY_TYPES = {
        "CalendarSyncQueue", "EventSeries", "PanchangamDates", "IntakeRequests", "Users", "EventTypes",
    }

    def __init__(self, repository: SyncRepository, *, environment: str = "development",
                 dataset_generation: str | None = None) -> None:
        self.repository = repository
        self.environment = environment
        self.dataset_generation = dataset_generation or self._system_dataset_generation() or "fixture-1"

    def _system_dataset_generation(self) -> str | None:
        """Read the authoritative generation marker without external calls."""
        for row in self.repository.list_rows("SystemState"):
            key = str(row.get("Key", "")).replace("_", "").lower()
            value = str(row.get("Value", "")).strip()
            if key in {"datasetgeneration", "generation"} and value:
                return value
        return None

    def bootstrap(self, user: ApplicationUser) -> BootstrapDataset:
        events = self.repository.list_rows("Events")
        assignments = self.repository.list_rows("EventAssignments")
        allowed_events = self._allowed_events(user, events, assignments)
        allowed_event_ids = {self._id(row, "EventID") for row in allowed_events}
        allowed_client_ids = {self._id(row, "ClientID") for row in allowed_events}
        records: dict[str, list[dict[str, Any]]] = {
            "Events": [self._project_event(user, row, assignments) for row in allowed_events],
            "Clients": [],
            "ClientContacts": [],
            "ClientImportantDates": [],
            "PanchangamDates": [],
            "EventAssignments": [],
            "Tasks": [],
            "IntakeRequests": [],
            "DetectedConflicts": [],
            "CalendarSyncQueue": [],
            "EventSeries": [],
            "Colleagues": [],
            "ColleagueContacts": [],
            "EventTypes": [],
            "Users": [],
        }
        for row in self.repository.list_rows("Clients"):
            projected = project_client(user, row, authorized_client_ids=allowed_client_ids)
            if projected is not None and not row.get("DeletedAt"):
                records["Clients"].append(projected)
        records["ClientContacts"] = [dict(row) for row in self.repository.list_rows("ClientContacts")
                                      if self._id(row, "ClientID") in allowed_client_ids and not row.get("DeletedAt")]
        records["EventAssignments"] = [projected for row in assignments
                                        for projected in [project_assignment(user, row)]
                                        if self._id(row, "EventID") in allowed_event_ids
                                        and projected is not None]
        records["ClientImportantDates"] = [dict(row) for row in self.repository.list_rows("ClientImportantDates")
                                            if self._id(row, "ClientID") in allowed_client_ids and not row.get("DeletedAt")]
        records["Tasks"] = self._project_tasks(user, allowed_event_ids)
        if user.role is Role.ADMIN:
            records["PanchangamDates"] = [dict(row) for row in self.repository.list_rows("PanchangamDates") if not row.get("DeletedAt")]
            records["IntakeRequests"] = [project_intake(user, row) for row in self.repository.list_rows("IntakeRequests") if not row.get("DeletedAt")]
        records["DetectedConflicts"] = self._project_conflicts(user, allowed_event_ids)
        if user.role is Role.ADMIN:
            records["CalendarSyncQueue"] = [dict(row) for row in self.repository.list_rows("CalendarSyncQueue") if not row.get("DeletedAt")]
            records["EventSeries"] = [dict(row) for row in self.repository.list_rows("EventSeries") if not row.get("DeletedAt")]
            records["Colleagues"] = [dict(row) for row in self.repository.list_rows("Colleagues") if not row.get("DeletedAt")]
            records["ColleagueContacts"] = [dict(row) for row in self.repository.list_rows("ColleagueContacts") if not row.get("DeletedAt")]
            records["EventTypes"] = [dict(row) for row in self.repository.list_rows("EventTypes") if not row.get("DeletedAt")]
            records["Users"] = [dict(row) for row in self.repository.list_rows("Users") if not row.get("DeletedAt")]
        else:
            assigned_colleague_ids = {str(user.colleague_id)} if user.colleague_id else set()
            records["Colleagues"] = [self._project_colleague(row, user) for row in self.repository.list_rows("Colleagues") if self._id(row, "ColleagueID") in assigned_colleague_ids and not row.get("DeletedAt")]
            records["ColleagueContacts"] = [dict(row) for row in self.repository.list_rows("ColleagueContacts") if self._id(row, "ColleagueID") in assigned_colleague_ids and not row.get("DeletedAt")]
        cursor = max((int(row["ChangeSeq"]) for row in self.repository.list_changes()), default=0)
        return BootstrapDataset(environment=self.environment, dataset_generation=self.dataset_generation,
                                cursor=cursor, records=records)

    def delta(self, user: ApplicationUser, cursor: int, *, limit: int = 200) -> DeltaPage:
        changes = self.repository.list_changes(cursor)
        page = changes[:limit]
        projected: list[SyncRecord] = []
        # Assistant authorization for each changed event/client/task depends on
        # the current assignment graph. Load that graph once per delta page;
        # consulting Sheets once per change would turn a modest delta into an
        # avoidable N+1 quota pattern.
        projection_events = self.repository.list_rows("Events") if user.role is Role.ASSISTANT and page else None
        projection_assignments = self.repository.list_rows("EventAssignments") if user.role is Role.ASSISTANT and page else None
        for change in page:
            payload = json.loads(change["PayloadJSON"]) if change.get("PayloadJSON") else None
            if change["Operation"] in {SyncOperation.DELETE.value, SyncOperation.REVOKE.value}:
                if user.role is Role.ASSISTANT and not self._assistant_revocation_allowed(
                    user, change["EntityType"], payload, events=projection_events, assignments=projection_assignments,
                ):
                    continue
                projected.append(SyncRecord(entity_type=change["EntityType"], entity_id=UUID(change["EntityID"]),
                                            operation=SyncOperation(change["Operation"]), payload=None,
                                            record_version=int(change["RecordVersion"]), detail_version=int(change["DetailVersion"])))
                if user.role is Role.ASSISTANT and change["EntityType"] == "EventAssignments":
                    projected.extend(self._assignment_access_revocations(
                        user, payload, events=projection_events, assignments=projection_assignments,
                    ))
                elif user.role is Role.ASSISTANT and change["EntityType"] == "Events":
                    projected.extend(self._event_access_revocations(
                        user, payload, events=projection_events, assignments=projection_assignments, include_event=False,
                    ))
                elif user.role is Role.ASSISTANT and change["EntityType"] == "Clients":
                    projected.extend(self._client_access_revocations(
                        user, payload, events=projection_events, assignments=projection_assignments,
                    ))
                continue
            authorized = self._payload_allowed(user, change["EntityType"], payload,
                                                events=projection_events, assignments=projection_assignments)
            if authorized and payload is not None:
                projected.append(SyncRecord(entity_type=change["EntityType"], entity_id=UUID(change["EntityID"]),
                                            operation=SyncOperation.UPSERT, payload=authorized,
                                            record_version=int(change["RecordVersion"]), detail_version=int(change["DetailVersion"])))
            elif user.role is Role.ASSISTANT and self._assistant_revocation_allowed(
                user, change["EntityType"], payload, events=projection_events, assignments=projection_assignments,
            ):
                # Access withdrawal is explicit; a previously cached record must not linger.
                projected.append(SyncRecord(entity_type=change["EntityType"], entity_id=UUID(change["EntityID"]),
                                            operation=SyncOperation.REVOKE, payload=None,
                                            record_version=int(change["RecordVersion"]), detail_version=int(change["DetailVersion"])))
                if change["EntityType"] == "EventAssignments":
                    projected.extend(self._assignment_access_revocations(
                        user, payload, events=projection_events, assignments=projection_assignments,
                    ))
        next_cursor = int(page[-1]["ChangeSeq"]) if page else cursor
        return DeltaPage(cursor=cursor, next_cursor=next_cursor, dataset_generation=self.dataset_generation,
                         has_more=len(changes) > limit, changes=projected)

    def _assignment_access_revocations(self, user: ApplicationUser, payload: dict[str, Any] | None, *,
                                       events: list[dict[str, Any]] | None,
                                       assignments: list[dict[str, Any]] | None) -> list[SyncRecord]:
        """Revoke dependent cached projections after an assistant loses access."""
        if payload is None or self._id(payload, "ColleagueID") != str(user.colleague_id):
            return []
        event_id = self._id(payload, "EventID")
        if not event_id:
            return []
        current_events = events if events is not None else self.repository.list_rows("Events")
        current_assignments = assignments if assignments is not None else self.repository.list_rows("EventAssignments")
        if any(self._id(row, "EventID") == event_id and self._id(row, "ColleagueID") == str(user.colleague_id)
               and not row.get("DeletedAt") for row in current_assignments):
            return []
        return self._event_access_revocations(user, payload, events=current_events, assignments=current_assignments,
                                              require_current_assignment=False)

    def _event_access_revocations(self, user: ApplicationUser, payload: dict[str, Any] | None, *,
                                  events: list[dict[str, Any]] | None,
                                  assignments: list[dict[str, Any]] | None,
                                  require_current_assignment: bool = True,
                                  include_event: bool = True) -> list[SyncRecord]:
        """Build dependent revocations when an assigned event leaves the cache."""
        if payload is None:
            return []
        event_id = self._id(payload, "EventID")
        if not event_id:
            return []
        current_events = events if events is not None else self.repository.list_rows("Events")
        current_assignments = assignments if assignments is not None else self.repository.list_rows("EventAssignments")
        if require_current_assignment and not any(self._id(row, "EventID") == event_id
                                                   and self._id(row, "ColleagueID") == str(user.colleague_id)
                                                   and not row.get("DeletedAt") for row in current_assignments):
            return []
        event = next((row for row in current_events if self._id(row, "EventID") == event_id), None)
        if event is None:
            return []
        client_id = self._id(event, "ClientID")
        dependent: list[tuple[str, str, int]] = []
        if include_event:
            dependent.append(("Events", event_id, int(event.get("Version") or 1)))
        own_event_ids = {self._id(row, "EventID") for row in current_assignments
                         if self._id(row, "ColleagueID") == str(user.colleague_id) and not row.get("DeletedAt")}
        authorized_client_ids = {self._id(row, "ClientID") for row in current_events
                                 if self._id(row, "EventID") in own_event_ids and not row.get("DeletedAt")}
        if client_id and client_id not in authorized_client_ids:
            clients = self.repository.list_rows("Clients")
            client = next((row for row in clients if self._id(row, "ClientID") == client_id), None)
            if client is not None:
                dependent.append(("Clients", client_id, int(client.get("Version") or 1)))
            for row in self.repository.list_rows("ClientContacts"):
                if self._id(row, "ClientID") == client_id and not row.get("DeletedAt"):
                    dependent.append(("ClientContacts", self._id(row, "ClientContactID"), int(row.get("Version") or 1)))
            for row in self.repository.list_rows("ClientImportantDates"):
                if self._id(row, "ClientID") == client_id and not row.get("DeletedAt"):
                    dependent.append(("ClientImportantDates", self._id(row, "ClientImportantDateID"), int(row.get("Version") or 1)))
        for row in self.repository.list_rows("Tasks"):
            if (self._id(row, "RelatedEntityID") == event_id
                    and self._id(row, "AssignedUserID") != str(user.user_id)
                    and not row.get("DeletedAt")):
                dependent.append(("Tasks", self._id(row, "TaskID"), int(row.get("Version") or 1)))
        for row in self.repository.list_rows("DetectedConflicts"):
            if (self._id(row, "EventID") == event_id or self._id(row, "RelatedEventID") == event_id) and not row.get("DeletedAt"):
                dependent.append(("DetectedConflicts", self._id(row, "ConflictID"), int(row.get("Version") or 1)))
        return [SyncRecord(entity_type=entity_type, entity_id=UUID(entity_id), operation=SyncOperation.REVOKE,
                           payload=None, record_version=version, detail_version=version)
                for entity_type, entity_id, version in dependent if entity_id]

    def _client_access_revocations(self, user: ApplicationUser, payload: dict[str, Any] | None, *,
                                   events: list[dict[str, Any]] | None,
                                   assignments: list[dict[str, Any]] | None) -> list[SyncRecord]:
        """Revoke contact/date details after an authorized client is archived."""
        if payload is None:
            return []
        client_id = self._id(payload, "ClientID")
        if not client_id:
            return []
        current_events = events if events is not None else self.repository.list_rows("Events")
        current_assignments = assignments if assignments is not None else self.repository.list_rows("EventAssignments")
        own_event_ids = {self._id(row, "EventID") for row in current_assignments
                         if self._id(row, "ColleagueID") == str(user.colleague_id) and not row.get("DeletedAt")}
        if not any(self._id(row, "ClientID") == client_id and self._id(row, "EventID") in own_event_ids
                   and not row.get("DeletedAt") for row in current_events):
            return []
        dependent: list[tuple[str, str, int]] = []
        for row in self.repository.list_rows("ClientContacts"):
            if self._id(row, "ClientID") == client_id and not row.get("DeletedAt"):
                dependent.append(("ClientContacts", self._id(row, "ClientContactID"), int(row.get("Version") or 1)))
        for row in self.repository.list_rows("ClientImportantDates"):
            if self._id(row, "ClientID") == client_id and not row.get("DeletedAt"):
                dependent.append(("ClientImportantDates", self._id(row, "ClientImportantDateID"), int(row.get("Version") or 1)))
        return [SyncRecord(entity_type=entity_type, entity_id=UUID(entity_id), operation=SyncOperation.REVOKE,
                           payload=None, record_version=version, detail_version=version)
                for entity_type, entity_id, version in dependent if entity_id]

    @staticmethod
    def _id(row: dict[str, Any], key: str) -> str:
        return str(row.get(key, ""))

    def _allowed_events(self, user: ApplicationUser, events: list[dict[str, Any]], assignments: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if user.role is Role.ADMIN:
            return [row for row in events if not row.get("DeletedAt")]
        own_event_ids = {self._id(row, "EventID") for row in assignments if self._id(row, "ColleagueID") == str(user.colleague_id) and not row.get("DeletedAt")}
        return [row for row in events if self._id(row, "EventID") in own_event_ids and not row.get("DeletedAt")]

    def _project_event(self, user: ApplicationUser, row: dict[str, Any], assignments: list[dict[str, Any]]) -> dict[str, Any]:
        assigned = {self._id(item, "ColleagueID") for item in assignments if self._id(item, "EventID") == self._id(row, "EventID")}
        return project_event(user, row, assigned_colleague_ids=assigned) or {}

    def _project_tasks(self, user: ApplicationUser, event_ids: set[str]) -> list[dict[str, Any]]:
        rows = self.repository.list_rows("Tasks")
        if user.role is Role.ADMIN:
            return [dict(row) for row in rows if not row.get("DeletedAt")]
        return [projected for row in rows
                for projected in [project_task(user, row, authorized_event_ids=event_ids)]
                if projected is not None and not row.get("DeletedAt")]

    def _project_conflicts(self, user: ApplicationUser, event_ids: set[str]) -> list[dict[str, Any]]:
        rows = [row for row in self.repository.list_rows("DetectedConflicts") if not row.get("DeletedAt")]
        if user.role is Role.ADMIN:
            return [dict(row) for row in rows]
        return [projected for row in rows
                for projected in [project_conflict(user, row, authorized_event_ids=event_ids)]
                if projected is not None]

    def _payload_allowed(self, user: ApplicationUser, entity_type: str, payload: dict[str, Any] | None,
                         *, events: list[dict[str, Any]] | None = None,
                         assignments: list[dict[str, Any]] | None = None) -> dict[str, Any] | None:
        if payload is None:
            return None
        if user.role is Role.ADMIN:
            return payload
        current_events = events if events is not None else self.repository.list_rows("Events")
        current_assignments = assignments if assignments is not None else self.repository.list_rows("EventAssignments")
        if entity_type == "Events":
            assigned_colleague_ids = {self._id(row, "ColleagueID") for row in current_assignments
                                      if self._id(row, "EventID") == self._id(payload, "EventID")
                                      and not row.get("DeletedAt")}
            return project_event(user, payload, assigned_colleague_ids=assigned_colleague_ids)
        if entity_type == "Clients":
            assigned_event_ids = {self._id(a, "EventID") for a in current_assignments
                                  if self._id(a, "ColleagueID") == str(user.colleague_id) and not a.get("DeletedAt")}
            event_ids = {self._id(row, "ClientID") for row in current_events
                         if self._id(row, "EventID") in assigned_event_ids
                         }
            return project_client(user, payload, authorized_client_ids=event_ids)
        if entity_type == "ClientContacts":
            assigned_event_ids = {self._id(a, "EventID") for a in current_assignments
                                  if self._id(a, "ColleagueID") == str(user.colleague_id) and not a.get("DeletedAt")}
            client_ids = {self._id(row, "ClientID") for row in current_events
                          if self._id(row, "EventID") in assigned_event_ids and not row.get("DeletedAt")}
            return payload if self._id(payload, "ClientID") in client_ids else None
        if entity_type == "ClientImportantDates":
            assigned_event_ids = {self._id(a, "EventID") for a in current_assignments
                                  if self._id(a, "ColleagueID") == str(user.colleague_id) and not a.get("DeletedAt")}
            client_ids = {self._id(row, "ClientID") for row in current_events
                          if self._id(row, "EventID") in assigned_event_ids}
            return payload if self._id(payload, "ClientID") in client_ids else None
        if entity_type == "EventAssignments":
            return project_assignment(user, payload)
        if entity_type == "Tasks":
            assigned_event_ids = {
                self._id(row, "EventID")
                for row in current_assignments
                if self._id(row, "ColleagueID") == str(user.colleague_id) and not row.get("DeletedAt")
            }
            return project_task(user, payload, authorized_event_ids=assigned_event_ids)
        if entity_type == "IntakeRequests":
            return project_intake(user, payload)
        if entity_type == "DetectedConflicts":
            event_ids = {self._id(row, "EventID") for row in current_assignments if self._id(row, "ColleagueID") == str(user.colleague_id)}
            return project_conflict(user, payload, authorized_event_ids=event_ids)
        if entity_type == "CalendarSyncQueue":
            return None
        if entity_type == "EventSeries":
            return None
        if entity_type == "Colleagues":
            colleague_id = self._id(payload, "ColleagueID")
            if colleague_id != str(user.colleague_id):
                return None
            return self._project_colleague(payload, user)
        if entity_type == "ColleagueContacts":
            return payload if self._id(payload, "ColleagueID") == str(user.colleague_id) else None
        if entity_type == "EventTypes":
            return None
        return None

    def _assistant_revocation_allowed(self, user: ApplicationUser, entity_type: str, payload: dict[str, Any] | None,
                                      *, events: list[dict[str, Any]] | None,
                                      assignments: list[dict[str, Any]] | None) -> bool:
        if entity_type in self._ASSISTANT_HIDDEN_ENTITY_TYPES or payload is None:
            return False
        if entity_type in {"Events", "Clients"}:
            # Assignment removal or event archival can withdraw a previously
            # visible record even when the current graph no longer contains it.
            return True
        if entity_type in {"EventAssignments", "Colleagues", "ColleagueContacts"}:
            owner_key = "ColleagueID"
            return self._id(payload, owner_key) == str(user.colleague_id)
        current_events = events if events is not None else self.repository.list_rows("Events")
        current_assignments = assignments if assignments is not None else self.repository.list_rows("EventAssignments")
        assigned_event_ids = {
            self._id(row, "EventID") for row in current_assignments
            if self._id(row, "ColleagueID") == str(user.colleague_id) and not row.get("DeletedAt")
        }
        if entity_type == "Tasks":
            return (self._id(payload, "AssignedUserID") == str(user.user_id)
                    or self._id(payload, "RelatedEntityID") in assigned_event_ids)
        if entity_type in {"ClientContacts", "ClientImportantDates"}:
            authorized_client_ids = {
                self._id(row, "ClientID") for row in current_events
                if self._id(row, "EventID") in assigned_event_ids and not row.get("DeletedAt")
            }
            return self._id(payload, "ClientID") in authorized_client_ids
        if entity_type == "DetectedConflicts":
            return (self._id(payload, "EventID") in assigned_event_ids
                    or self._id(payload, "RelatedEventID") in assigned_event_ids
                    or self._id(payload, "ColleagueID") == str(user.colleague_id))
        return False

    @staticmethod
    def _project_colleague(row: dict[str, Any], user: ApplicationUser) -> dict[str, Any]:
        projected = dict(row)
        if user.role is Role.ASSISTANT:
            projected.pop("Notes", None)
        return projected


class UnavailableSyncService:
    """Fail-closed default until a credentialed Sheets adapter is configured."""

    def bootstrap(self, user: ApplicationUser) -> BootstrapDataset:
        raise SyncIntegrationUnavailable("authoritative sync repository is not configured")

    def delta(self, user: ApplicationUser, cursor: int, *, limit: int = 200) -> DeltaPage:
        raise SyncIntegrationUnavailable("authoritative sync repository is not configured")
