from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import BaseModel, Field

from app.auth.models import ApplicationUser
from app.models.enums import OutreachChannel, Role
from app.repositories.transactional import MutationRequest, TransactionalInMemorySheetsRepository


class OutreachLaunch(BaseModel):
    entity_type: str = Field(pattern="^(EVENT|CLIENT|ASSIGNMENT)$")
    entity_id: UUID
    channel: OutreachChannel
    context: dict[str, Any] = Field(default_factory=dict)


class OutreachResult(BaseModel):
    outreach_id: UUID
    replayed: bool = False
    launched_at: datetime


class OutreachNotFoundError(KeyError):
    pass


class OutreachPermissionError(PermissionError):
    pass


class OutreachService:
    def __init__(self, repository: TransactionalInMemorySheetsRepository) -> None:
        self.repository = repository

    def launch(self, user: ApplicationUser, data: OutreachLaunch, *, request_id: UUID,
               now: datetime | None = None) -> OutreachResult:
        self._authorize_target(user, data.entity_type, data.entity_id)
        prior = self.repository.get_processed(request_id)
        if prior is not None:
            return OutreachResult(outreach_id=UUID(str(prior.record["OutreachID"])), replayed=True,
                                  launched_at=datetime.fromisoformat(str(prior.record["LaunchedAt"])))
        launched_at = (now or datetime.now(UTC)).astimezone(UTC)
        outreach_id = uuid5(NAMESPACE_URL, f"vadhiyar/outreach/{request_id}")
        result = self.repository.apply(MutationRequest(request_id=request_id, user_id=user.user_id, user_email=user.email,
            action="outreach.launch", entity_type="OutreachLog", entity_id=outreach_id, operation="CREATE", record={
                "OutreachID": str(outreach_id), "EntityType": data.entity_type, "EntityID": str(data.entity_id),
                "Channel": data.channel.value, "LaunchedAt": launched_at.isoformat(), "UserID": str(user.user_id),
                "UserEmail": user.email, "RequestID": str(request_id), "ContextJSON": data.context,
            }), now=now)
        return OutreachResult(outreach_id=outreach_id, replayed=result.replayed, launched_at=launched_at)

    def _authorize_target(self, user: ApplicationUser, entity_type: str, entity_id: UUID) -> None:
        if user.role is Role.ADMIN:
            if self.repository.get_row({"EVENT": "Events", "CLIENT": "Clients", "ASSIGNMENT": "EventAssignments"}[entity_type], entity_id) is None:
                raise OutreachNotFoundError(entity_id)
            return
        if entity_type == "ASSIGNMENT":
            row = self.repository.get_row("EventAssignments", entity_id)
            if row is None or row.get("DeletedAt"): raise OutreachNotFoundError(entity_id)
            if str(row.get("ColleagueID")) != str(user.colleague_id): raise OutreachPermissionError("target is not assigned to the current assistant")
            return
        event_ids = {str(row.get("EventID")) for row in self.repository.list_rows("EventAssignments")
                     if str(row.get("ColleagueID")) == str(user.colleague_id) and not row.get("DeletedAt")}
        if entity_type == "EVENT":
            if str(entity_id) not in event_ids: raise OutreachPermissionError("event is not assigned to the current assistant")
            return
        client = self.repository.get_row("Clients", entity_id)
        if client is None or client.get("DeletedAt"): raise OutreachNotFoundError(entity_id)
        if not any(str(row.get("ClientID")) == str(entity_id) and str(row.get("EventID")) in event_ids and not row.get("DeletedAt")
                   for row in self.repository.list_rows("Events")):
            raise OutreachPermissionError("client is not relevant to the current assistant")


class OutreachServiceUnavailable(RuntimeError):
    pass


class UnavailableOutreachService:
    def launch(self, *args, **kwargs): raise OutreachServiceUnavailable("authoritative outreach repository is not configured")
