from __future__ import annotations

import json
from datetime import date
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PanchangamCandidateRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    ritual_type: str = Field(min_length=1, alias="ritualType")
    requested_start: date = Field(alias="requestedStart")
    requested_end: date = Field(alias="requestedEnd")
    panchangam_profile_id: str = Field(min_length=1, alias="panchangamProfileId")
    event_type_id: UUID | None = Field(default=None, alias="eventTypeId")
    required_tithi: str | None = Field(default=None, alias="requiredTithi")
    required_nakshatra: str | None = Field(default=None, alias="requiredNakshatra")
    require_amavasya: bool = Field(default=False, alias="requireAmavasya")
    family_tradition: str | None = Field(default=None, alias="familyTradition")


class PanchangamCandidate(BaseModel):
    observance_date: date = Field(alias="observanceDate")
    status: str = "SUGGESTED"
    ritual_type: str = Field(alias="ritualType")
    time_window_start_local: str | None = Field(default=None, alias="timeWindowStartLocal")
    time_window_end_local: str | None = Field(default=None, alias="timeWindowEndLocal")
    reason_codes: list[str] = Field(default_factory=list, alias="reasonCodes")
    explanation: str
    warnings: list[str] = Field(default_factory=list)
    panchangam_profile_id: str = Field(alias="panchangamProfileId")
    calendar_tradition: str = Field(alias="calendarTradition")
    source_label: str = Field(alias="sourceLabel")
    source_version: str = Field(alias="sourceVersion")
    source_revision: str = Field(alias="sourceRevision")
    requires_explicit_acceptance: bool = Field(default=True, alias="requiresExplicitAcceptance")


class PanchangamCandidateResult(BaseModel):
    candidates: list[PanchangamCandidate] = Field(default_factory=list)
    unresolved_reason_codes: list[str] = Field(default_factory=list, alias="unresolvedReasonCodes")
    unresolved_explanation: str = Field(default="", alias="unresolvedExplanation")


def _value(row: dict[str, Any], camel: str, sheet: str, default: Any = None) -> Any:
    return row.get(camel, row.get(sheet, default))


def _as_bool(value: Any) -> bool:
    if isinstance(value, str):
        return value.strip().lower() in {"true", "1", "yes"}
    return bool(value)


def _warnings(row: dict[str, Any]) -> list[str]:
    raw = _value(row, "sourceWarningJSON", "SourceWarningJSON", "[]")
    if isinstance(raw, list):
        return [str(item) for item in raw]
    try:
        parsed = json.loads(str(raw))
    except (TypeError, ValueError, json.JSONDecodeError):
        return ["SOURCE_WARNING_METADATA_INVALID"]
    return [str(item) for item in parsed] if isinstance(parsed, list) else ["SOURCE_WARNING_METADATA_INVALID"]


def apply_event_type_requirements(request: PanchangamCandidateRequest, event_type: dict[str, Any]) -> PanchangamCandidateRequest:
    """Apply only an explicit structured panchangam block from EventTypes."""
    raw = event_type.get("DefaultRequirements")
    if not raw:
        return request
    try:
        parsed = json.loads(raw) if isinstance(raw, str) else raw
    except (TypeError, ValueError, json.JSONDecodeError) as error:
        raise ValueError("EventType DefaultRequirements must contain valid JSON") from error
    if not isinstance(parsed, dict) or parsed.get("panchangam") is None:
        return request
    conditions = parsed["panchangam"]
    if not isinstance(conditions, dict):
        raise ValueError("EventType panchangam requirements must be an object")
    allowed = {"requiredTithi", "requiredNakshatra", "requireAmavasya", "familyTradition"}
    unknown = sorted(set(conditions) - allowed)
    if unknown:
        raise ValueError(f"Unsupported EventType panchangam requirement: {unknown[0]}")
    updates = {key: value for key, value in conditions.items() if value is not None}
    return request.model_copy(update={
        "required_tithi": updates.get("requiredTithi", request.required_tithi),
        "required_nakshatra": updates.get("requiredNakshatra", request.required_nakshatra),
        "require_amavasya": updates.get("requireAmavasya", request.require_amavasya),
        "family_tradition": updates.get("familyTradition", request.family_tradition),
    })


def find_panchangam_candidates(rows: list[dict[str, Any]], request: PanchangamCandidateRequest) -> PanchangamCandidateResult:
    if request.requested_end < request.requested_start:
        raise ValueError("requestedEnd must not precede requestedStart")

    candidates: list[PanchangamCandidate] = []
    for row in rows:
        try:
            observance_date = date.fromisoformat(str(_value(row, "observanceDate", "GregorianDate")))
        except ValueError:
            continue
        if not request.requested_start <= observance_date <= request.requested_end:
            continue
        if str(_value(row, "panchangamProfileId", "PanchangamProfileID", "")) != request.panchangam_profile_id:
            continue
        if not _as_bool(_value(row, "verified", "Verified", False)):
            continue
        tithi = str(_value(row, "tithi", "Tithi", ""))
        nakshatra = str(_value(row, "nakshatra", "Nakshatra", ""))
        is_amavasya = _as_bool(_value(row, "isAmavasya", "IsAmavasya", False))
        reason_codes: list[str] = []
        if request.required_tithi:
            if tithi != request.required_tithi:
                continue
            reason_codes.append("TITHI_MATCH")
        if request.required_nakshatra:
            if nakshatra != request.required_nakshatra:
                continue
            reason_codes.append("NAKSHATRA_MATCH")
        if request.require_amavasya or request.required_tithi == "AMAVASYA":
            if not is_amavasya:
                continue
            reason_codes.append("AMAVASYA_MATCH")
        if not reason_codes:
            reason_codes.append("PROFILE_DATE_MATCH")
        family_context = f" for {request.family_tradition} family tradition" if request.family_tradition else ""
        conditions = ", ".join(reason_codes)
        candidates.append(PanchangamCandidate(
            observanceDate=observance_date,
            ritualType=request.ritual_type,
            timeWindowStartLocal=_value(row, "sunriseLocal", "SunriseLocal"),
            timeWindowEndLocal=_value(row, "sunsetLocal", "SunsetLocal"),
            reasonCodes=reason_codes,
            explanation=f"Curated Panchangam row matches {conditions}{family_context}. This is a suggestion pending explicit acceptance.",
            warnings=_warnings(row),
            panchangamProfileId=request.panchangam_profile_id,
            calendarTradition=str(_value(row, "calendarTradition", "CalendarTradition", "")),
            sourceLabel=str(_value(row, "sourceLabel", "SourceLabel", "")),
            sourceVersion=str(_value(row, "sourceVersion", "SourceVersion", "")),
            sourceRevision=str(_value(row, "sourceRevision", "SourceRevision", "")),
        ))
    if candidates:
        return PanchangamCandidateResult(candidates=candidates)
    conditions = request.required_tithi or request.required_nakshatra or ("Amavasya" if request.require_amavasya else "approved Panchangam conditions")
    return PanchangamCandidateResult(
        unresolvedReasonCodes=["NO_APPROVED_MATCH"],
        unresolvedExplanation=f"No verified curated Panchangam row matched {conditions} for {request.ritual_type} in the requested date range.",
    )
