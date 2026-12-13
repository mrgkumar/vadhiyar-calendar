from __future__ import annotations

from datetime import date
import json
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class RitualProfile(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    family_tradition: Literal["TAMIL", "KANNADA", "TELUGU", "MALAYALAM"] | None = Field(default=None, alias="familyTradition")
    requires_lineage_details: bool = Field(default=False, alias="requiresLineageDetails")
    gotra: str | None = None
    pravara: str | None = None
    janma_nakshatra: str | None = Field(default=None, alias="janmaNakshatra")
    janma_rashi: str | None = Field(default=None, alias="janmaRashi")
    previous_annual_observance_date: date | None = Field(default=None, alias="previousAnnualObservanceDate")

    @model_validator(mode="after")
    def validate_purpose_gate(self) -> "RitualProfile":
        lineage_values = (self.gotra, self.pravara, self.janma_nakshatra, self.janma_rashi)
        if any(value for value in lineage_values) and not self.requires_lineage_details:
            raise ValueError("requiresLineageDetails must be true when lineage details are supplied")
        return self


def parse_ritual_profile(value: Any) -> RitualProfile:
    if value is None:
        return RitualProfile()
    if isinstance(value, RitualProfile):
        return value
    if not isinstance(value, dict):
        raise ValueError("ritual profile must be an object")
    allowed = {"familyTradition", "requiresLineageDetails", "gotra", "pravara", "janmaNakshatra", "janmaRashi", "previousAnnualObservanceDate"}
    unknown = sorted(set(value) - allowed)
    if unknown:
        raise ValueError(f"Unsupported ritual profile field: {unknown[0]}")
    try:
        return RitualProfile.model_validate(value)
    except ValueError:
        raise


_REQUIRED_PROFILE_FIELDS = {
    "FAMILY_TRADITION": ("family_tradition", "family tradition"),
    "GOTRA": ("gotra", "gotra"),
    "PRAVARA": ("pravara", "pravara"),
    "JANMA_NAKSHATRA": ("janma_nakshatra", "Janma Nakshatra"),
    "JANMA_RASHI": ("janma_rashi", "Janma Rashi"),
    "PREVIOUS_ANNUAL_OBSERVANCE_DATE": ("previous_annual_observance_date", "previous annual observance date"),
}


def required_ritual_profile_fields(event_type: dict[str, Any]) -> list[str]:
    raw = event_type.get("DefaultRequirements")
    if not raw:
        return []
    try:
        requirements = json.loads(raw) if isinstance(raw, str) else raw
    except (TypeError, ValueError, json.JSONDecodeError) as error:
        raise ValueError("EventType DefaultRequirements must contain valid JSON") from error
    panchangam = requirements.get("panchangam") if isinstance(requirements, dict) else None
    if panchangam is None:
        return []
    if not isinstance(panchangam, dict):
        raise ValueError("EventType panchangam requirements must be an object")
    values = panchangam.get("requiredClientProfileFields", [])
    if not isinstance(values, list) or any(not isinstance(value, str) for value in values):
        raise ValueError("requiredClientProfileFields must be an array of strings")
    normalized = [value.upper() for value in values]
    unknown = sorted(set(normalized) - set(_REQUIRED_PROFILE_FIELDS))
    if unknown:
        raise ValueError(f"Unsupported client ritual profile requirement: {unknown[0]}")
    return list(dict.fromkeys(normalized))


def validate_client_ritual_profile(client_row: dict[str, Any], event_type: dict[str, Any]) -> None:
    required = required_ritual_profile_fields(event_type)
    if not required:
        return
    raw_profile = client_row.get("PanchangamRitualProfileJSON")
    if isinstance(raw_profile, str):
        try:
            raw_profile = json.loads(raw_profile)
        except json.JSONDecodeError as error:
            raise ValueError("client Panchangam ritual profile is invalid JSON") from error
    profile = parse_ritual_profile(raw_profile)
    for field_name in required:
        attribute, label = _REQUIRED_PROFILE_FIELDS[field_name]
        if getattr(profile, attribute) in (None, ""):
            raise ValueError(f"client ritual profile requires {label} for this ritual")
