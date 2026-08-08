from __future__ import annotations

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Path, status
from pydantic import BaseModel, ConfigDict, Field

from app.auth.dependencies import current_session, require_admin_session, require_csrf
from app.auth.models import AuthenticatedSession
from app.models.enums import TaskRelatedEntityType, TaskStatus
from app.repositories.transactional import IdempotencyConflict, RepositoryVersionConflict
from app.services.tasks import (TaskCreate, TaskMutationResult, TaskNotFoundError, TaskService,
                                TaskServiceUnavailable, TaskTargetError, UnavailableTaskService)
from app.runtime import get_runtime_repository

router = APIRouter(prefix="/tasks", tags=["tasks"])


class TaskInput(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    related_entity_type: TaskRelatedEntityType = Field(alias="relatedEntityType")
    related_entity_id: UUID | None = Field(default=None, alias="relatedEntityId")
    title: str = Field(min_length=1)
    due_at_utc: datetime | None = Field(default=None, alias="dueAtUtc")
    timezone: str | None = None
    assigned_user_id: UUID | None = Field(default=None, alias="assignedUserId")
    task_status: TaskStatus = Field(alias="taskStatus")
    is_blocking: bool = Field(alias="isBlocking")
    waiting_on: str | None = Field(default=None, alias="waitingOn")
    note: str | None = None

    def to_domain(self) -> TaskCreate:
        return TaskCreate.model_validate(self.model_dump())


class TaskPatch(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    related_entity_type: TaskRelatedEntityType | None = Field(default=None, alias="relatedEntityType")
    related_entity_id: UUID | None = Field(default=None, alias="relatedEntityId")
    title: str | None = Field(default=None, min_length=1)
    due_at_utc: datetime | None = Field(default=None, alias="dueAtUtc")
    timezone: str | None = None
    assigned_user_id: UUID | None = Field(default=None, alias="assignedUserId")
    task_status: TaskStatus | None = Field(default=None, alias="taskStatus")
    is_blocking: bool | None = Field(default=None, alias="isBlocking")
    waiting_on: str | None = Field(default=None, alias="waitingOn")
    note: str | None = None

    def to_patch(self) -> dict[str, object]:
        names = {"related_entity_type": "RelatedEntityType", "related_entity_id": "RelatedEntityID", "title": "Title",
                 "due_at_utc": "DueAtUTC", "timezone": "Timezone", "assigned_user_id": "AssignedUserID",
                 "task_status": "TaskStatus", "is_blocking": "IsBlocking", "waiting_on": "WaitingOn", "note": "Note"}
        result = {}
        for key, value in self.model_dump(exclude_unset=True).items():
            if key == "due_at_utc" and value is not None:
                value = value.astimezone().isoformat()
            result[names[key]] = value.value if hasattr(value, "value") else str(value) if isinstance(value, UUID) else value
        return result


def get_task_service() -> TaskService | UnavailableTaskService:
    repo = get_runtime_repository()
    return TaskService(repo) if repo else UnavailableTaskService()


@router.get("", operation_id="listTasks", response_model=list[dict[str, object]])
def list_tasks(session: AuthenticatedSession = Depends(current_session), service=Depends(get_task_service)):
    try: return service.list(session.user)
    except TaskServiceUnavailable as error: raise HTTPException(status_code=503, detail="TASK_SERVICE_UNAVAILABLE") from error


@router.post("", operation_id="createTask", response_model=TaskMutationResult, status_code=status.HTTP_201_CREATED)
def create_task(payload: TaskInput, idempotency_key: UUID = Header(alias="Idempotency-Key"),
                session: AuthenticatedSession = Depends(require_admin_session), _csrf: str = Depends(require_csrf), service=Depends(get_task_service)):
    try: return service.create(session.user, payload.to_domain(), request_id=idempotency_key)
    except TaskServiceUnavailable as error: raise HTTPException(status_code=503, detail="TASK_SERVICE_UNAVAILABLE") from error
    except PermissionError as error: raise HTTPException(status_code=403, detail="FORBIDDEN") from error
    except TaskTargetError as error: raise HTTPException(status_code=422, detail=str(error)) from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error: raise HTTPException(status_code=409, detail="MUTATION_CONFLICT") from error


@router.get("/{task_id}", operation_id="getTask", response_model=dict[str, object])
def get_task(task_id: Annotated[UUID, Path(alias="taskId")], session: AuthenticatedSession = Depends(current_session), service=Depends(get_task_service)):
    try:
        result = service.get(session.user, task_id)
    except TaskServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="TASK_SERVICE_UNAVAILABLE") from error
    if result is None:
        raise HTTPException(status_code=404, detail="NOT_FOUND")
    return result


@router.patch("/{task_id}", operation_id="updateTask", response_model=TaskMutationResult)
def update_task(task_id: Annotated[UUID, Path(alias="taskId")], payload: TaskPatch, idempotency_key: UUID = Header(alias="Idempotency-Key"),
                expected_version: int = Header(alias="If-Match-Version", ge=1), session: AuthenticatedSession = Depends(current_session),
                _csrf: str = Depends(require_csrf), service=Depends(get_task_service)):
    try: return service.update(session.user, task_id, payload.to_patch(), expected_version=expected_version, request_id=idempotency_key)
    except TaskServiceUnavailable as error: raise HTTPException(status_code=503, detail="TASK_SERVICE_UNAVAILABLE") from error
    except TaskNotFoundError as error: raise HTTPException(status_code=404, detail="NOT_FOUND") from error
    except PermissionError as error: raise HTTPException(status_code=403, detail="FORBIDDEN") from error
    except TaskTargetError as error: raise HTTPException(status_code=422, detail=str(error)) from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error: raise HTTPException(status_code=409, detail="VERSION_CONFLICT" if isinstance(error, RepositoryVersionConflict) else "MUTATION_CONFLICT") from error


@router.delete("/{task_id}", operation_id="archiveTask", status_code=status.HTTP_204_NO_CONTENT)
def archive_task(task_id: Annotated[UUID, Path(alias="taskId")], idempotency_key: UUID = Header(alias="Idempotency-Key"), expected_version: int = Header(alias="If-Match-Version", ge=1),
                 session: AuthenticatedSession = Depends(current_session), _csrf: str = Depends(require_csrf), service=Depends(get_task_service)):
    try: service.archive(session.user, task_id, expected_version=expected_version, request_id=idempotency_key)
    except TaskServiceUnavailable as error: raise HTTPException(status_code=503, detail="TASK_SERVICE_UNAVAILABLE") from error
    except TaskNotFoundError as error: raise HTTPException(status_code=404, detail="NOT_FOUND") from error
    except PermissionError as error: raise HTTPException(status_code=403, detail="FORBIDDEN") from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error: raise HTTPException(status_code=409, detail="VERSION_CONFLICT" if isinstance(error, RepositoryVersionConflict) else "MUTATION_CONFLICT") from error
    return None
