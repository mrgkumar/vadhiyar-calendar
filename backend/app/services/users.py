from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import BaseModel, Field

from app.auth.models import ApplicationUser
from app.models.enums import Role
from app.repositories.transactional import MutationRequest, RepositoryVersionConflict, TransactionalInMemorySheetsRepository


class UserAccessCreate(BaseModel):
    google_subject: str = Field(min_length=1)
    email: str = Field(min_length=3)
    display_name: str = Field(min_length=1)
    role: Role
    colleague_id: UUID | None = None
    active: bool


class UserAccessMutationResult(BaseModel):
    user_id: UUID
    version: int
    authorization_version: int
    replayed: bool = False


class UserAccessRepository(Protocol):
    def list_rows(self, sheet_name: str) -> list[dict[str, Any]]: ...

    def get_row(self, sheet: str, entity_id: UUID) -> dict[str, Any] | None: ...

    def apply(self, request: MutationRequest, *, now: datetime | None = None): ...


class UserAccessConflict(ValueError):
    pass


class UserAccessNotFoundError(KeyError):
    pass


class UserAccessService:
    def __init__(self, repository: UserAccessRepository) -> None:
        self.repository = repository

    def list(self) -> list[dict[str, Any]]:
        return [dict(row) for row in self.repository.list_rows("Users") if not row.get("DeletedAt")]

    def create(self, actor: ApplicationUser, data: UserAccessCreate, *, request_id: UUID,
               now: datetime | None = None) -> UserAccessMutationResult:
        user_id = uuid5(NAMESPACE_URL, f"vadhiyar/user/{request_id}")
        existing = self.repository.get_row("Users", user_id)
        timestamp = (existing or {}).get("CreatedAt") or (now or datetime.now(UTC)).astimezone(UTC).isoformat()
        request = MutationRequest(
            request_id=request_id, user_id=actor.user_id, user_email=actor.email,
            action="user-access.create", entity_type="Users", entity_id=user_id, operation="CREATE", record={
                "UserID": str(user_id), "GoogleSubject": data.google_subject, "Email": data.email,
                "DisplayName": data.display_name, "Role": data.role.value, "ColleagueID": str(data.colleague_id) if data.colleague_id else None,
                "Active": data.active, "AuthorizationVersion": 1, "LastLoginAt": None, "Version": 1,
                "CreatedAt": timestamp, "CreatedBy": str(actor.user_id), "UpdatedAt": timestamp,
                "UpdatedBy": str(actor.user_id), "DeletedAt": None,
            },
        )
        if self.repository.get_processed(request_id) is not None:
            result = self.repository.apply(request, now=now)
        else:
            for row in self.repository.list_rows("Users"):
                if row.get("GoogleSubject") == data.google_subject and not row.get("DeletedAt") and str(row.get("UserID")) != str(user_id):
                    raise UserAccessConflict("Google subject is already authorized")
            result = self.repository.apply(request, now=now)
        return UserAccessMutationResult(user_id=user_id, version=result.version,
                                        authorization_version=int(result.record["AuthorizationVersion"]), replayed=result.replayed)

    def update(self, actor: ApplicationUser, user_id: UUID, patch: dict[str, Any], *, expected_version: int,
               request_id: UUID, now: datetime | None = None) -> UserAccessMutationResult:
        existing = self.repository.get_row("Users", user_id)
        if existing is None or existing.get("DeletedAt"):
            raise UserAccessNotFoundError(user_id)
        prior = getattr(self.repository, "get_processed", lambda _request_id: None)(request_id)
        if prior is not None:
            return UserAccessMutationResult(user_id=user_id, version=prior.version,
                                            authorization_version=int(prior.record["AuthorizationVersion"]), replayed=True)
        if "GoogleSubject" in patch:
            for row in self.repository.list_rows("Users"):
                if row.get("GoogleSubject") == patch["GoogleSubject"] and str(row.get("UserID")) != str(user_id) and not row.get("DeletedAt"):
                    raise UserAccessConflict("Google subject is already authorized")
        authorization_fields = {"GoogleSubject", "Role", "ColleagueID", "Active"}
        if authorization_fields.intersection(patch):
            patch = {**patch, "AuthorizationVersion": int(existing.get("AuthorizationVersion", 1)) + 1}
        result = self.repository.apply(MutationRequest(
            request_id=request_id, user_id=actor.user_id, user_email=actor.email,
            action="user-access.update", entity_type="Users", entity_id=user_id,
            operation="UPDATE", record=patch, expected_version=expected_version,
        ), now=now)
        return UserAccessMutationResult(user_id=user_id, version=result.version,
                                        authorization_version=int(result.record["AuthorizationVersion"]), replayed=result.replayed)


class UserAccessServiceUnavailable(RuntimeError):
    pass


class UnavailableUserAccessService:
    def list(self, *args, **kwargs): raise UserAccessServiceUnavailable("authoritative Users repository is not configured")
    def create(self, *args, **kwargs): raise UserAccessServiceUnavailable("authoritative Users repository is not configured")
    def update(self, *args, **kwargs): raise UserAccessServiceUnavailable("authoritative Users repository is not configured")
