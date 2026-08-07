from typing import Any
from uuid import uuid4

import pytest

from app.auth.composition import compose_google_auth_service
from app.auth.dependencies import clear_auth_service_cache, get_auth_service
from app.auth.service import AuthenticationError
from app.auth.models import ApplicationUser
from app.config import Settings
from app.models.enums import Role
from app.repositories.sheet_schema import SheetSchema


class FakeSheetsService:
    def __init__(self, rows: list[dict[str, Any]]) -> None:
        self.rows = rows

    def spreadsheets(self) -> "FakeSheetsService":
        return self

    def values(self) -> "FakeSheetsService":
        return self

    def get(self, **kwargs: Any) -> "FakeSheetsService":
        return self

    def execute(self) -> dict[str, Any]:
        columns = SheetSchema().worksheets["Users"]
        return {"values": [columns] + [[row.get(column, "") for column in columns] for row in self.rows]}


def settings() -> Settings:
    return Settings(
        auth_mode="google", google_oauth_client_id="fictional-client-id",
        operational_spreadsheet_id="fictional-sheet", calendar_id="fictional-calendar",
        panchangam_source_spreadsheet_id="fictional-panchangam",
        session_secret="fictional-session-secret-long-enough",
    )


def test_google_auth_composition_uses_verified_subject_and_users_sheet() -> None:
    user_id = uuid4()
    service = compose_google_auth_service(
        settings(),
        sheets_service=FakeSheetsService([{
            "UserID": str(user_id), "GoogleSubject": "subject-1", "Email": "admin@example.test",
            "DisplayName": "Fictional Admin", "Role": "ADMIN", "Active": "TRUE", "AuthorizationVersion": "1",
        }]),
        token_verify=lambda token, audience: {
            "sub": "subject-1", "email": "admin@example.test", "name": "Fictional Admin", "email_verified": True,
        },
    )

    token, session = service.exchange("fictional-token")

    assert isinstance(session.user, ApplicationUser)
    assert session.user.role is Role.ADMIN
    assert service.authenticate(token).user.user_id == user_id


def test_unavailable_auth_mode_does_not_accept_development_credentials() -> None:
    configured = settings().model_copy(update={"auth_mode": "unavailable"})
    clear_auth_service_cache()

    with pytest.raises(AuthenticationError, match="AUTH_REQUIRED"):
        get_auth_service(configured).exchange("fictional-token")
