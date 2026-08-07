from __future__ import annotations

from typing import Any

from app.auth.google_identity import GoogleIdentityVerifier, TokenVerify
from app.auth.service import AuthService
from app.auth.sessions import SessionManager
from app.auth.sheets_users import SheetsUserDirectory
from app.config import Settings
from app.repositories.google_sheets import GoogleSheetsRepository


def compose_google_auth_service(
    settings: Settings,
    *,
    sheets_service: Any | None = None,
    token_verify: TokenVerify | None = None,
) -> AuthService:
    """Compose the credentialed auth path without exposing Google credentials.

    Dependencies are injectable for tests. The default path uses ADC through
    ``build_sheets_service`` and reads authorization only from the protected
    Users worksheet.
    """
    if sheets_service is None:
        from app.google_clients import build_sheets_service

        sheets_service = build_sheets_service()
    repository = GoogleSheetsRepository(settings.operational_spreadsheet_id, sheets_service)
    return AuthService(
        GoogleIdentityVerifier(settings.google_oauth_client_id, token_verify),
        SheetsUserDirectory(repository),
        SessionManager(settings.session_secret),
    )
