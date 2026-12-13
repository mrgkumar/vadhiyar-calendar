import json

import pytest

from app.domain.ritual_profile import required_ritual_profile_fields, validate_client_ritual_profile


def test_event_type_can_require_purpose_specific_client_ritual_fields() -> None:
    event_type = {"DefaultRequirements": json.dumps({"panchangam": {"requiredClientProfileFields": ["GOTRA", "JANMA_NAKSHATRA"]}})}

    assert required_ritual_profile_fields(event_type) == ["GOTRA", "JANMA_NAKSHATRA"]
    validate_client_ritual_profile({"PanchangamRitualProfileJSON": {"requiresLineageDetails": True, "gotra": "FICTIONAL_GOTRA", "janmaNakshatra": "FICTIONAL_NAKSHATRA"}}, event_type)


def test_missing_purpose_specific_client_ritual_field_is_rejected() -> None:
    event_type = {"DefaultRequirements": {"panchangam": {"requiredClientProfileFields": ["PREVIOUS_ANNUAL_OBSERVANCE_DATE"]}}}

    with pytest.raises(ValueError, match="previous annual observance date"):
        validate_client_ritual_profile({"PanchangamRitualProfileJSON": {"requiresLineageDetails": False}}, event_type)


def test_ritual_requirement_vocabulary_rejects_unknown_fields() -> None:
    with pytest.raises(ValueError, match="Unsupported client ritual profile requirement"):
        required_ritual_profile_fields({"DefaultRequirements": {"panchangam": {"requiredClientProfileFields": ["HOROSCOPE"]}}})
