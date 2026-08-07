from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    environment: Literal["local", "test", "production"] = "local"
    auth_mode: Literal["unavailable", "google"] = "unavailable"
    app_origin: str = "http://localhost:5173"
    api_origin: str = "http://localhost:8000"
    google_oauth_client_id: str = Field(..., validation_alias="GOOGLE_OAUTH_CLIENT_ID")
    operational_spreadsheet_id: str = Field(..., validation_alias="OPERATIONAL_SPREADSHEET_ID")
    calendar_id: str = Field(..., validation_alias="CALENDAR_ID")
    default_timezone: str = "Asia/Kolkata"
    panchangam_source_spreadsheet_id: str = Field(..., validation_alias="PANCHANGAM_SOURCE_SPREADSHEET_ID")
    panchangam_source_worksheet: str = "Panchangam"
    session_secret: str = Field(..., validation_alias="SESSION_SECRET", min_length=16)
    session_cookie_name: str = "vadhiyar_session"
    session_cookie_secure: bool = False

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)


@lru_cache
def get_settings() -> Settings:
    return Settings()
