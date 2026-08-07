from __future__ import annotations

from typing import Any, Protocol
from uuid import UUID

from app.auth.models import ApplicationUser
from app.models.enums import Role


class UsersRepository(Protocol):
    def list_rows(self, sheet_name: str) -> list[dict[str, Any]]: ...


class SheetsUserDirectory:
    """Resolve active application authorization from the protected Users sheet."""

    def __init__(self, repository: UsersRepository) -> None:
        self.repository = repository

    def find_active_by_subject(self, subject: str) -> ApplicationUser | None:
        for row in self.repository.list_rows("Users"):
            if row.get("GoogleSubject") != subject or row.get("DeletedAt"):
                continue
            if not _as_bool(row.get("Active")):
                continue
            try:
                return ApplicationUser(
                    user_id=UUID(str(row["UserID"])), google_subject=subject,
                    email=str(row["Email"]), display_name=str(row["DisplayName"]),
                    role=Role(str(row["Role"])),
                    colleague_id=UUID(str(row["ColleagueID"])) if row.get("ColleagueID") else None,
                    active=True, authorization_version=int(row.get("AuthorizationVersion", 1)),
                )
            except (KeyError, TypeError, ValueError):
                # Invalid authorization data must not grant access.
                continue
        return None


def _as_bool(value: Any) -> bool:
    return value is True or str(value).strip().upper() in {"TRUE", "1", "YES"}
