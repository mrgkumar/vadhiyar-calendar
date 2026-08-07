from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, status

from app.auth.dependencies import current_session, require_csrf
from app.auth.models import AuthenticatedSession
from app.models.enums import OutreachChannel
from app.repositories.transactional import IdempotencyConflict, RepositoryVersionConflict
from app.services.outreach import (OutreachLaunch, OutreachNotFoundError, OutreachPermissionError, OutreachResult,
                                   OutreachService, OutreachServiceUnavailable, UnavailableOutreachService)
from app.runtime import get_runtime_repository

router = APIRouter(prefix="/outreach", tags=["outreach"])


def get_outreach_service() -> OutreachService | UnavailableOutreachService:
    repo = get_runtime_repository()
    return OutreachService(repo) if repo else UnavailableOutreachService()


@router.post("", operation_id="recordOutreachLaunch", response_model=OutreachResult, status_code=status.HTTP_201_CREATED)
def launch_outreach(payload: OutreachLaunch, idempotency_key: UUID = Header(alias="Idempotency-Key"),
                    session: AuthenticatedSession = Depends(current_session), _csrf: str = Depends(require_csrf),
                    service=Depends(get_outreach_service)):
    try: return service.launch(session.user, payload, request_id=idempotency_key)
    except OutreachServiceUnavailable as error: raise HTTPException(status_code=503, detail="OUTREACH_SERVICE_UNAVAILABLE") from error
    except OutreachNotFoundError as error: raise HTTPException(status_code=404, detail="NOT_FOUND") from error
    except OutreachPermissionError as error: raise HTTPException(status_code=403, detail="FORBIDDEN") from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error: raise HTTPException(status_code=409, detail="MUTATION_CONFLICT") from error
