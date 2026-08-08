from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Path

from app.auth.dependencies import require_admin_session, require_csrf
from app.auth.models import AuthenticatedSession
from app.repositories.transactional import IdempotencyConflict, RepositoryVersionConflict
from app.services.calendar_queue import CalendarQueueNotFoundError, CalendarQueueService, CalendarQueueServiceUnavailable, UnavailableCalendarQueueService
from app.runtime import get_runtime_repository

router = APIRouter(prefix="/calendar/queue", tags=["calendar"])


def get_calendar_queue_service():
    repo = get_runtime_repository()
    return CalendarQueueService(repo) if repo else UnavailableCalendarQueueService()


@router.get("", operation_id="listCalendarSyncQueue", response_model=list[dict[str, object]])
def list_calendar_queue(session: AuthenticatedSession = Depends(require_admin_session), service=Depends(get_calendar_queue_service)):
    try: return service.list(session.user)
    except CalendarQueueServiceUnavailable as error: raise HTTPException(status_code=503, detail="CALENDAR_QUEUE_UNAVAILABLE") from error


@router.post("/{queue_id}/retry", operation_id="retryCalendarQueueItem")
def retry_calendar_queue(queue_id: Annotated[UUID, Path(alias="queueId")], idempotency_key: UUID = Header(alias="Idempotency-Key"), expected_version: int = Header(alias="If-Match-Version", ge=1),
                         session: AuthenticatedSession = Depends(require_admin_session), _csrf: str = Depends(require_csrf), service=Depends(get_calendar_queue_service)):
    try: return service.retry(session.user, queue_id, expected_version=expected_version, request_id=idempotency_key)
    except PermissionError as error: raise HTTPException(status_code=403, detail="FORBIDDEN") from error
    except CalendarQueueServiceUnavailable as error: raise HTTPException(status_code=503, detail="CALENDAR_QUEUE_UNAVAILABLE") from error
    except CalendarQueueNotFoundError as error: raise HTTPException(status_code=404, detail="NOT_FOUND") from error
    except RepositoryVersionConflict as error: raise HTTPException(status_code=409, detail="VERSION_CONFLICT") from error
    except IdempotencyConflict as error: raise HTTPException(status_code=409, detail="MUTATION_CONFLICT") from error
