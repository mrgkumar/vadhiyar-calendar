from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import BaseModel, Field

from app.auth.models import ApplicationUser
from app.domain.state import derive_coverage, derive_readiness
from app.models.enums import EventReadinessStatus, Role, TaskRelatedEntityType, TaskStatus
from app.repositories.transactional import MutationRequest
from app.services.events import EventService


class TaskCreate(BaseModel):
    related_entity_type: TaskRelatedEntityType
    related_entity_id: UUID | None = None
    title: str = Field(min_length=1)
    due_at_utc: datetime | None = None
    timezone: str | None = None
    assigned_user_id: UUID | None = None
    task_status: TaskStatus
    is_blocking: bool
    waiting_on: str | None = None
    note: str | None = None


class TaskMutationResult(BaseModel):
    task_id: UUID
    version: int
    task_status: TaskStatus
    replayed: bool = False


class TaskRepository(Protocol):
    def list_rows(self, sheet_name: str) -> list[dict[str, Any]]: ...
    def get_row(self, sheet: str, entity_id: UUID) -> dict[str, Any] | None: ...
    def apply(self, request: MutationRequest, *, now: datetime | None = None): ...
    def apply_batch(self, requests: list[MutationRequest], *, now: datetime | None = None): ...
    def get_processed(self, request_id: UUID): ...


class TaskNotFoundError(KeyError):
    pass


class TaskTargetError(ValueError):
    pass


class TaskService:
    def __init__(self, repository: TaskRepository) -> None:
        self.repository = repository
        self.events = EventService(repository)

    def list(self, user: ApplicationUser) -> list[dict[str, Any]]:
        rows = [row for row in self.repository.list_rows("Tasks") if not row.get("DeletedAt")]
        if user.role is Role.ADMIN:
            return rows
        event_ids = {str(row.get("EventID")) for row in self.repository.list_rows("EventAssignments")
                     if str(row.get("ColleagueID")) == str(user.colleague_id) and not row.get("DeletedAt")}
        return [row for row in rows if str(row.get("AssignedUserID")) == str(user.user_id)
                or (row.get("RelatedEntityType") == TaskRelatedEntityType.EVENT.value and str(row.get("RelatedEntityID")) in event_ids)]

    def get(self, user: ApplicationUser, task_id: UUID) -> dict[str, Any] | None:
        return next((dict(row) for row in self.list(user) if str(row.get("TaskID")) == str(task_id)), None)

    def create(self, user: ApplicationUser, data: TaskCreate, *, request_id: UUID,
               now: datetime | None = None) -> TaskMutationResult:
        if user.role is not Role.ADMIN:
            raise PermissionError("only administrators may create tasks")
        task_id = uuid5(NAMESPACE_URL, f"vadhiyar/task/{request_id}")
        timestamp = (now or datetime.now(UTC)).astimezone(UTC).isoformat()
        record = {
            "TaskID": str(task_id), "RelatedEntityType": data.related_entity_type.value,
            "RelatedEntityID": str(data.related_entity_id) if data.related_entity_id else None,
            "Title": data.title, "DueAtUTC": data.due_at_utc.astimezone(UTC).isoformat() if data.due_at_utc else None,
            "Timezone": data.timezone, "AssignedUserID": str(data.assigned_user_id) if data.assigned_user_id else None,
            "TaskStatus": data.task_status.value, "IsBlocking": data.is_blocking, "WaitingOn": data.waiting_on,
            "Note": data.note, "Version": 1, "CreatedAt": timestamp, "CreatedBy": str(user.user_id),
            "UpdatedAt": timestamp, "UpdatedBy": str(user.user_id), "DeletedAt": None,
        }
        request = MutationRequest(request_id=request_id, user_id=user.user_id, user_email=user.email,
            action="task.create", entity_type="Tasks", entity_id=task_id, operation="CREATE", record=record)
        if self.repository.get_processed(request_id) is not None:
            result = self.repository.apply(request, now=now)
        else:
            self._validate_target(data.related_entity_type, data.related_entity_id)
            if data.assigned_user_id is not None:
                self._require_user(data.assigned_user_id)
            requests = [request, *self._event_recalculation_requests(user, None, record, request_id=request_id, now=now)]
            result = self._apply_requests(requests, now=now)[0]
        return TaskMutationResult(task_id=task_id, version=result.version, task_status=data.task_status, replayed=result.replayed)

    def update(self, user: ApplicationUser, task_id: UUID, patch: dict[str, Any], *, expected_version: int,
               request_id: UUID, now: datetime | None = None) -> TaskMutationResult:
        existing = self.repository.get_row("Tasks", task_id)
        if existing is None or existing.get("DeletedAt"):
            raise TaskNotFoundError(task_id)
        if user.role is not Role.ADMIN and str(existing.get("AssignedUserID")) != str(user.user_id):
            raise PermissionError("task is not assigned to the current assistant")
        if user.role is not Role.ADMIN and set(patch) - {"TaskStatus", "WaitingOn", "Note"}:
            raise PermissionError("assistants may update only task progress fields")
        merged = dict(existing)
        merged.update(patch)
        if "RelatedEntityType" in patch or "RelatedEntityID" in patch:
            self._validate_target(TaskRelatedEntityType(str(merged["RelatedEntityType"])),
                                  UUID(str(merged["RelatedEntityID"])) if merged.get("RelatedEntityID") else None)
        if "AssignedUserID" in patch and merged.get("AssignedUserID"):
            self._require_user(UUID(str(merged["AssignedUserID"])))
        request = MutationRequest(request_id=request_id, user_id=user.user_id, user_email=user.email,
            action="task.update", entity_type="Tasks", entity_id=task_id, operation="UPDATE", record=patch,
            expected_version=expected_version)
        if self.repository.get_processed(request_id) is not None:
            result = self.repository.apply(request, now=now)
            return TaskMutationResult(task_id=task_id, version=result.version,
                                      task_status=TaskStatus(str(merged["TaskStatus"])), replayed=result.replayed)
        requests = [request, *self._event_recalculation_requests(user, existing, merged, request_id=request_id, now=now)]
        result = self._apply_requests(requests, now=now)[0]
        return TaskMutationResult(task_id=task_id, version=result.version,
                                  task_status=TaskStatus(str(merged["TaskStatus"])), replayed=result.replayed)

    def archive(self, user: ApplicationUser, task_id: UUID, *, expected_version: int, request_id: UUID,
                now: datetime | None = None) -> None:
        existing = self.repository.get_row("Tasks", task_id)
        if existing is None or existing.get("DeletedAt"):
            raise TaskNotFoundError(task_id)
        if user.role is not Role.ADMIN:
            raise PermissionError("only administrators may archive tasks")
        request = MutationRequest(request_id=request_id, user_id=user.user_id, user_email=user.email,
            action="task.archive", entity_type="Tasks", entity_id=task_id, operation="DELETE", record={},
            expected_version=expected_version)
        if self.repository.get_processed(request_id) is not None:
            self.repository.apply(request, now=now)
            return
        self._apply_requests([request, *self._event_recalculation_requests(user, existing, None, request_id=request_id, now=now)], now=now)

    def _event_recalculation_requests(self, user: ApplicationUser, previous: dict[str, Any] | None,
                                      current: dict[str, Any] | None, *, request_id: UUID,
                                      now: datetime | None) -> list[MutationRequest]:
        event_ids = {
            str(row.get("RelatedEntityID"))
            for row in (previous, current)
            if row and row.get("RelatedEntityType") == TaskRelatedEntityType.EVENT.value and row.get("RelatedEntityID")
        }
        requests: list[MutationRequest] = []
        for event_id_text in sorted(event_ids):
            event_id = UUID(event_id_text)
            event = self.repository.get_row("Events", event_id)
            if event is None or event.get("DeletedAt"):
                continue
            task_rows = []
            for row in self.repository.list_rows("Tasks"):
                if row.get("DeletedAt") or str(row.get("RelatedEntityID")) != event_id_text:
                    continue
                if previous and str(row.get("TaskID")) == str(previous.get("TaskID")):
                    if current is None or str(current.get("RelatedEntityID")) != event_id_text:
                        continue
                    row = current
                task_rows.append(row)
            if current and str(current.get("RelatedEntityType")) == TaskRelatedEntityType.EVENT.value \
                    and str(current.get("RelatedEntityID")) == event_id_text \
                    and not any(str(row.get("TaskID")) == str(current.get("TaskID")) for row in task_rows):
                task_rows.append(current)
            state = self.events._state_from_row(event, tasks_override=task_rows)
            readiness = derive_readiness(state, now=now)
            coverage = derive_coverage(state)
            requests.append(MutationRequest(
                request_id=uuid5(NAMESPACE_URL, f"{request_id}/event-readiness/{event_id_text}"),
                user_id=user.user_id, user_email=user.email, action="task.recalculate_event",
                entity_type="Events", entity_id=event_id, operation="UPDATE", record={
                    "AssistantCoverageStatus": coverage.status.value,
                    "ReadinessStatus": readiness.status.value,
                    "ReadinessReasonJSON": [reason.model_dump() for reason in readiness.reasons],
                    "LastOperationalCalculatedAt": (now or datetime.now(UTC)).astimezone(UTC).isoformat(),
                }, expected_version=int(event.get("Version", 1)),
            ))
        return requests

    def _apply_requests(self, requests: list[MutationRequest], *, now: datetime | None):
        apply_batch = getattr(self.repository, "apply_batch", None)
        return apply_batch(requests, now=now) if apply_batch else [self.repository.apply(requests[0], now=now)]

    def _validate_target(self, kind: TaskRelatedEntityType, entity_id: UUID | None) -> None:
        if kind is TaskRelatedEntityType.NONE:
            if entity_id is not None:
                raise TaskTargetError("standalone tasks cannot have a related entity")
            return
        if entity_id is None:
            raise TaskTargetError("relatedEntityId is required for linked tasks")
        sheet = {TaskRelatedEntityType.EVENT: "Events", TaskRelatedEntityType.CLIENT: "Clients",
                 TaskRelatedEntityType.ASSIGNMENT: "EventAssignments", TaskRelatedEntityType.INTAKE: "IntakeRequests"}[kind]
        if self.repository.get_row(sheet, entity_id) is None:
            raise TaskTargetError("related entity was not found")

    def _require_user(self, user_id: UUID) -> None:
        row = self.repository.get_row("Users", user_id)
        if row is None or row.get("DeletedAt") or not self._as_bool(row.get("Active")):
            raise TaskTargetError("assigned user was not found or is inactive")

    @staticmethod
    def _as_bool(value: Any) -> bool:
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.strip().lower() in {"true", "1", "yes"}
        return bool(value)


class TaskServiceUnavailable(RuntimeError):
    pass


class UnavailableTaskService:
    def list(self, *args, **kwargs): raise TaskServiceUnavailable("authoritative task repository is not configured")
    def get(self, *args, **kwargs): raise TaskServiceUnavailable("authoritative task repository is not configured")
    def create(self, *args, **kwargs): raise TaskServiceUnavailable("authoritative task repository is not configured")
    def update(self, *args, **kwargs): raise TaskServiceUnavailable("authoritative task repository is not configured")
    def archive(self, *args, **kwargs): raise TaskServiceUnavailable("authoritative task repository is not configured")
