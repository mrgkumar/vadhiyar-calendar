import pytest

from app.domain.ritual_profile import parse_ritual_profile


def test_ritual_profile_accepts_family_tradition_without_collecting_horoscope() -> None:
    profile = parse_ritual_profile({"familyTradition": "TAMIL"})

    assert profile.family_tradition == "TAMIL"
    assert profile.gotra is None
    assert profile.janma_nakshatra is None


def test_ritual_profile_requires_explicit_purpose_for_lineage_details() -> None:
    with pytest.raises(ValueError, match="requiresLineageDetails"):
        parse_ritual_profile({"familyTradition": "TAMIL", "gotra": "FICTIONAL_GOTRA"})


def test_ritual_profile_rejects_arbitrary_horoscope_fields() -> None:
    with pytest.raises(ValueError, match="Unsupported ritual profile field"):
        parse_ritual_profile({"familyTradition": "TAMIL", "planetaryPositions": {}})
