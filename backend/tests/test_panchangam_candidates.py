from datetime import date

from app.services.panchangam import PanchangamCandidateRequest, apply_event_type_requirements, find_panchangam_candidates


def test_candidate_matching_returns_explainable_non_authoritative_suggestion() -> None:
    rows = [
        {
            "GregorianDate": "2027-07-18", "PanchangamProfileID": "vakya-thanjavur",
            "CalendarTradition": "VAKYA", "Tithi": "AMAVASYA", "Nakshatra": "PUSHYA",
            "IsAmavasya": True, "SunriseLocal": "06:03", "SunsetLocal": "18:36",
            "SourceLabel": "Vakya Panchangam", "SourceVersion": "v24.12.0",
            "SourceRevision": "fictional-revision", "Verified": True,
            "SourceWarningJSON": "[]",
        },
        {
            "GregorianDate": "2027-07-19", "PanchangamProfileID": "vakya-thanjavur",
            "CalendarTradition": "VAKYA", "Tithi": "SHUKLA_PRATHAMA", "Nakshatra": "ASHLESHA",
            "IsAmavasya": False, "SunriseLocal": "06:03", "SunsetLocal": "18:36",
            "SourceLabel": "Vakya Panchangam", "SourceVersion": "v24.12.0",
            "SourceRevision": "fictional-revision", "Verified": True,
            "SourceWarningJSON": "[]",
        },
    ]

    result = find_panchangam_candidates(
        rows,
        PanchangamCandidateRequest(
            ritual_type="AMAVASYA_TARPANAM",
            requested_start=date(2027, 7, 18),
            requested_end=date(2027, 7, 20),
            panchangam_profile_id="vakya-thanjavur",
            required_tithi="AMAVASYA",
            family_tradition="TAMIL",
        ),
    )

    assert len(result.candidates) == 1
    candidate = result.candidates[0]
    assert candidate.observance_date == date(2027, 7, 18)
    assert candidate.status == "SUGGESTED"
    assert candidate.time_window_start_local == "06:03"
    assert candidate.time_window_end_local == "18:36"
    assert candidate.reason_codes == ["TITHI_MATCH", "AMAVASYA_MATCH"]
    assert "AMAVASYA" in candidate.explanation
    assert candidate.source_revision == "fictional-revision"
    assert candidate.requires_explicit_acceptance is True


def test_candidate_matching_explains_unresolved_condition_without_mutating_rows() -> None:
    rows = [{
        "GregorianDate": "2027-07-18", "PanchangamProfileID": "vakya-thanjavur",
        "CalendarTradition": "VAKYA", "Tithi": "SHUKLA_PRATHAMA", "Nakshatra": "ROHINI",
        "IsAmavasya": False, "SourceLabel": "Vakya Panchangam", "SourceVersion": "v24.12.0",
        "SourceRevision": "fictional-revision", "Verified": True, "SourceWarningJSON": "[]",
    }]
    before = [dict(row) for row in rows]

    result = find_panchangam_candidates(
        rows,
        PanchangamCandidateRequest(
            ritual_type="AMAVASYA_TARPANAM",
            requested_start=date(2027, 7, 18),
            requested_end=date(2027, 7, 18),
            panchangam_profile_id="vakya-thanjavur",
            required_tithi="AMAVASYA",
        ),
    )

    assert result.candidates == []
    assert result.unresolved_reason_codes == ["NO_APPROVED_MATCH"]
    assert "AMAVASYA" in result.unresolved_explanation
    assert rows == before


def test_event_type_requirements_supply_curated_panchangam_conditions() -> None:
    request = PanchangamCandidateRequest(
        ritual_type="AMAVASYA_TARPANAM", requested_start=date(2027, 7, 18), requested_end=date(2027, 7, 20),
        panchangam_profile_id="vakya-thanjavur",
    )
    event_type = {
        "EventTypeID": "fictional-amavasya",
        "Name": "Fictional Amavasya Tarpanam",
        "DefaultRequirements": '{"panchangam":{"requiredTithi":"AMAVASYA","requireAmavasya":true,"familyTradition":"TAMIL"}}',
    }

    enriched = apply_event_type_requirements(request, event_type)

    assert enriched.required_tithi == "AMAVASYA"
    assert enriched.require_amavasya is True
    assert enriched.family_tradition == "TAMIL"


def test_candidate_applies_priest_availability_and_travel_buffer_to_source_window() -> None:
    rows = [{
        "GregorianDate": "2027-07-18", "PanchangamProfileID": "vakya-thanjavur",
        "CalendarTradition": "VAKYA", "Tithi": "AMAVASYA", "IsAmavasya": True,
        "SunriseLocal": "06:00", "SunsetLocal": "18:00", "SourceLabel": "Fictional Vakya",
        "SourceVersion": "fictional-v1", "SourceRevision": "fictional-revision", "Verified": True,
        "SourceWarningJSON": "[]",
    }]

    result = find_panchangam_candidates(rows, PanchangamCandidateRequest(
        ritual_type="AMAVASYA_TARPANAM", requested_start=date(2027, 7, 18), requested_end=date(2027, 7, 18),
        panchangam_profile_id="vakya-thanjavur", require_amavasya=True,
        priest_available_start_local="08:00", priest_available_end_local="12:00", travel_buffer_minutes=30,
    ))

    candidate = result.candidates[0]
    assert candidate.time_window_start_local == "08:30"
    assert candidate.time_window_end_local == "11:30"
    assert "PRIEST_AVAILABILITY_MATCH" in candidate.reason_codes
    assert "TRAVEL_BUFFER_APPLIED" in candidate.warnings


def test_candidate_explains_when_priest_availability_leaves_no_schedulable_window() -> None:
    rows = [{
        "GregorianDate": "2027-07-18", "PanchangamProfileID": "vakya-thanjavur",
        "CalendarTradition": "VAKYA", "Tithi": "AMAVASYA", "IsAmavasya": True,
        "SunriseLocal": "06:00", "SunsetLocal": "18:00", "SourceLabel": "Fictional Vakya",
        "SourceVersion": "fictional-v1", "SourceRevision": "fictional-revision", "Verified": True,
        "SourceWarningJSON": "[]",
    }]

    result = find_panchangam_candidates(rows, PanchangamCandidateRequest(
        ritual_type="AMAVASYA_TARPANAM", requested_start=date(2027, 7, 18), requested_end=date(2027, 7, 18),
        panchangam_profile_id="vakya-thanjavur", require_amavasya=True,
        priest_available_start_local="19:00", priest_available_end_local="20:00",
    ))

    assert result.candidates == []
    assert result.unresolved_reason_codes == ["NO_SCHEDULABLE_MATCH"]
    assert "priest availability" in result.unresolved_explanation.lower()
