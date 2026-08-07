from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.models.enums import Role


class VerifiedGoogleIdentity(BaseModel):
    subject: str
    email: str
    display_name: str


class ApplicationUser(BaseModel):
    user_id: UUID
    google_subject: str
    email: str
    display_name: str
    role: Role
    colleague_id: UUID | None = None
    active: bool = True
    authorization_version: int = 1


class SessionClaims(BaseModel):
    session_id: str
    user_id: UUID
    google_subject: str
    role: Role
    csrf_token: str
    issued_at: datetime
    expires_at: datetime


class AuthenticatedSession(BaseModel):
    claims: SessionClaims
    user: ApplicationUser
