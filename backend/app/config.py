from functools import lru_cache
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    environment: Literal["local", "test", "production"] = "local"
    auth_mode: Literal["unavailable", "google"] = "unavailable"
    app_origin: str = "http://localhost:5173"
    api_origin: str = "http://localhost:8000"
    # External identifiers are intentionally empty in credential-free local
    # mode. Production validation below requires all of them explicitly.
    google_oauth_client_id: str = Field(default="", validation_alias="GOOGLE_OAUTH_CLIENT_ID")
    operational_spreadsheet_id: str = Field(default="", validation_alias="OPERATIONAL_SPREADSHEET_ID")
    calendar_id: str = Field(default="", validation_alias="CALENDAR_ID")
    default_timezone: str = "Asia/Kolkata"
    panchangam_source_spreadsheet_id: str = Field(default="", validation_alias="PANCHANGAM_SOURCE_SPREADSHEET_ID")
    panchangam_source_worksheet: str = "Panchangam"
    session_secret: str = Field(default="local-development-session-secret", validation_alias="SESSION_SECRET", min_length=16)
    session_cookie_name: str = "vadhiyar_session"
    session_cookie_secure: bool = False
    session_cookie_samesite: Literal["lax", "strict", "none"] = Field(default="lax", validation_alias="SESSION_COOKIE_SAMESITE")
    google_mutations_enabled: bool = Field(default=False, validation_alias="GOOGLE_MUTATIONS_ENABLED")

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    @field_validator("app_origin", "api_origin", mode="before")
    @classmethod
    def normalize_origin(cls, value: object) -> str:
        if not isinstance(value, str):
            raise ValueError("origins must be strings")
        origin = value.strip().rstrip("/")
        parsed = urlsplit(origin)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc or parsed.path or parsed.query or parsed.fragment:
            raise ValueError("origins must be absolute HTTP(S) origins without a path")
        if parsed.username or parsed.password:
            raise ValueError("origins must not contain credentials")
        return origin

    @model_validator(mode="after")
    def production_security_requirements(self) -> "Settings":
        if self.environment == "production":
            if self.auth_mode != "google":
                raise ValueError("production requires auth_mode=google")
            if self.session_cookie_samesite == "none" and not self.session_cookie_secure:
                raise ValueError("SameSite=None requires secure session cookies")
            if not self.session_cookie_secure:
                raise ValueError("production requires secure session cookies")
            if not self.app_origin.startswith("https://") or not self.api_origin.startswith("https://"):
                raise ValueError("production app and API origins must use HTTPS")
            required = {
                "GOOGLE_OAUTH_CLIENT_ID": self.google_oauth_client_id,
                "OPERATIONAL_SPREADSHEET_ID": self.operational_spreadsheet_id,
                "CALENDAR_ID": self.calendar_id,
                "PANCHANGAM_SOURCE_SPREADSHEET_ID": self.panchangam_source_spreadsheet_id,
            }
            missing = [name for name, value in required.items() if not value.strip() or value.startswith("replace-with-")]
            if missing:
                raise ValueError(f"production requires configured values: {', '.join(missing)}")
            if self.session_secret.startswith("replace-with-") or self.session_secret == "local-development-session-secret":
                raise ValueError("production requires configured SESSION_SECRET")
            if not self.google_mutations_enabled:
                raise ValueError("production requires GOOGLE_MUTATIONS_ENABLED=true after concurrency approval")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
