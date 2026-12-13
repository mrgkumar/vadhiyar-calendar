from __future__ import annotations

from datetime import date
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
