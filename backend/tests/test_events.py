from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest

from app.api.events import EventInput, EventPatch, create_event, get_event, list_events, update_event, archive_event
from app.auth.models import ApplicationUser, AuthenticatedSession, SessionClaims
from app.models.enums import AssignmentStatus, EventLifecycleStatus, RecordState, Role
from app.repositories.transactional import MutationRequest, TransactionalInMemorySheetsRepository
from app.services.clients import ClientCreationService
from app.services.assignments import AssignmentCreate, AssignmentService
from app.services.colleagues import ColleagueCreate, ColleagueMutationService
from app.services.event_types import EventTypeCreate, EventTypeService
from app.services.events import EventCreate, EventService
from app.domain.entities import ClientCreateInput
from app.tests_support import client_create_input


def admin() -> ApplicationUser:
    return ApplicationUser(user_id=uuid4(), google_subject="admin", email="admin@example.test", display_name="Fictional Admin", role=Role.ADMIN)


def session(user: ApplicationUser) -> AuthenticatedSession:
    now = datetime.now(UTC)
    return AuthenticatedSession(claims=SessionClaims(session_id="fixture", user_id=user.user_id, google_subject=user.google_subject,
                             role=user.role, csrf_token="csrf", issued_at=now, expires_at=now + timedelta(hours=1)), user=user)


def test_tentative_event_persists_explainable_state_and_provenance() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    event_type_id = EventTypeService(repo).create(owner, EventTypeCreate(name="Fictional Homam", record_state="ACTIVE"), request_id=uuid4()).event_type_id
    service = EventService(repo)
    result = service.create(owner, EventCreate(client_id=client_id, event_type_id=event_type_id, title="Fictional ceremony",
                              start_datetime_utc=datetime(2026, 8, 8, 10, tzinfo=UTC), end_datetime_utc=datetime(2026, 8, 8, 11, tzinfo=UTC),
                              timezone="Asia/Kolkata", lifecycle_status=EventLifecycleStatus.TENTATIVE), request_id=uuid4())
    assert result.readiness_status.value == "NOT_EVALUATED"
    assert any(reason["code"] == "LIFECYCLE_NOT_CONFIRMED" for reason in result.readiness_reasons)
    row = repo.get_row("Events", result.event_id)
    assert row["OccurrenceSource"] == "MANUAL" and row["ReadinessReasonJSON"]
    assert row["CoverageRequired"] is False


def test_event_type_only_requests_ritual_profile_fields_when_configured() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_input = ClientCreateInput.model_validate({**client_create_input().model_dump(), "panchangamRitualProfile": {"familyTradition": "TAMIL"}})
    client_id = ClientCreationService(repo).create(client_input, request_id=uuid4()).client_id
    event_type_id = EventTypeService(repo).create(owner, EventTypeCreate(
        name="Fictional Shraddha", record_state=RecordState.ACTIVE,
        default_requirements='{"panchangam":{"requiredClientProfileFields":["GOTRA"]}}',
    ), request_id=uuid4()).event_type_id
    data = EventCreate(client_id=client_id, event_type_id=event_type_id, title="Fictional ritual",
                       start_datetime_utc=datetime(2026, 8, 8, 10, tzinfo=UTC), timezone="Asia/Kolkata",
                       lifecycle_status=EventLifecycleStatus.TENTATIVE)
    with pytest.raises(ValueError, match="gotra"):
        EventService(repo).create(owner, data, request_id=uuid4())
    assert repo.list_rows("Events") == []


def test_event_api_create_list_and_detail_routes_use_service() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    service = EventService(repo)
    payload = EventInput.model_validate({"clientId": str(client_id), "title": "Fictional ceremony", "startDateTimeUtc": "2026-08-08T10:00:00Z",
                                         "endDateTimeUtc": "2026-08-08T11:00:00Z", "timezone": "Asia/Kolkata", "lifecycleStatus": "TENTATIVE", "coverageRequired": False, "calendarProjectionRequired": False})
    result = create_event(payload, uuid4(), session(owner), "csrf", service)
    assert result.version == 1
    assert list_events(session(owner), service)[0]["EventID"] == str(result.event_id)
    assert get_event(result.event_id, session(owner), service).event["Title"] == "Fictional ceremony"


def test_assistant_event_detail_contains_only_own_assignment_projection() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    event = EventService(repo).create(owner, EventCreate(
        client_id=ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id,
        title="Fictional assigned ceremony", start_datetime_utc=datetime(2026, 8, 8, 10, tzinfo=UTC),
        end_datetime_utc=datetime(2026, 8, 8, 11, tzinfo=UTC), timezone="Asia/Kolkata",
        location="Fictional locality", lifecycle_status=EventLifecycleStatus.CONFIRMED,
        client_confirmation_status="CONFIRMED", coverage_required=True), request_id=uuid4())
    colleagues = ColleagueMutationService(repo)
    own_colleague = colleagues.create(owner, ColleagueCreate(display_name="Fictional Own Colleague", record_state=RecordState.ACTIVE), request_id=uuid4())
    other_colleague = colleagues.create(owner, ColleagueCreate(display_name="Fictional Other Colleague", record_state=RecordState.ACTIVE), request_id=uuid4())
    assignments = AssignmentService(repo)
    own = assignments.create(owner, AssignmentCreate(event_id=event.event_id, colleague_id=own_colleague.colleague_id,
        assigned_role="ASSISTANT", assignment_status=AssignmentStatus.CONFIRMED), request_id=uuid4())
    assignments.create(owner, AssignmentCreate(event_id=event.event_id, colleague_id=other_colleague.colleague_id,
        assigned_role="LEAD", assignment_status=AssignmentStatus.CONFIRMED), request_id=uuid4())
    assistant = ApplicationUser(user_id=uuid4(), google_subject="own-assistant", email="own@example.test",
                                display_name="Fictional Own Assistant", role=Role.ASSISTANT,
                                colleague_id=own_colleague.colleague_id)
    detail = EventService(repo).get(assistant, event.event_id)
    assert detail is not None
    assert [item["AssignmentID"] for item in detail.assignments] == [str(own.assignment_id)]
    assert "CreatedBy" not in detail.assignments[0]
    assert "UpdatedBy" not in detail.assignments[0]


def test_assistant_cannot_mutate_events_at_service_boundary() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    assistant = ApplicationUser(user_id=uuid4(), google_subject="event-assistant", email="event-assistant@example.test",
                                display_name="Fictional Assistant", role=Role.ASSISTANT)
    service = EventService(repo)
    data = EventCreate(client_id=client_id, title="Fictional protected event",
        start_datetime_utc=datetime(2026, 8, 8, 10, tzinfo=UTC), timezone="Asia/Kolkata",
        lifecycle_status=EventLifecycleStatus.TENTATIVE)
    with pytest.raises(PermissionError, match="administrators"):
        service.create(assistant, data, request_id=uuid4())
    created = service.create(owner, data, request_id=uuid4())
    with pytest.raises(PermissionError, match="administrators"):
        service.update(assistant, created.event_id, {"Title": "Fictional changed"}, expected_version=1, request_id=uuid4())
    with pytest.raises(PermissionError, match="administrators"):
        service.archive(assistant, created.event_id, expected_version=1, request_id=uuid4())


def test_event_detail_includes_conflicts_linked_as_related_event() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    service = EventService(repo)
    primary = service.create(owner, EventCreate(client_id=client_id, title="Fictional primary ceremony",
        start_datetime_utc=datetime(2026, 8, 8, 10, tzinfo=UTC), timezone="Asia/Kolkata",
        lifecycle_status=EventLifecycleStatus.TENTATIVE), request_id=uuid4())
    related = service.create(owner, EventCreate(client_id=client_id, title="Fictional related ceremony",
        start_datetime_utc=datetime(2026, 8, 8, 12, tzinfo=UTC), timezone="Asia/Kolkata",
        lifecycle_status=EventLifecycleStatus.TENTATIVE), request_id=uuid4())
    timestamp = "2026-08-01T00:00:00+00:00"
    repo.append_rows("DetectedConflicts", [{
        "ConflictID": str(uuid4()), "EventID": str(primary.event_id), "RelatedEventID": str(related.event_id),
        "ColleagueID": None, "ConflictType": "TIME_BUFFER", "Severity": "WARNING", "ReasonCode": "TIME_BUFFER",
        "ReasonText": "Fictional related-event buffer requires review.", "SuggestedAction": "Review the schedule.",
        "ConflictStatus": "OPEN", "DetectedAt": timestamp, "LastCalculatedAt": timestamp,
        "RuleID": str(uuid4()), "RuleVersion": 1, "ResolvedAt": None, "ResolvedBy": None, "Version": 1,
        "CreatedAt": timestamp, "CreatedBy": str(owner.user_id), "UpdatedAt": timestamp,
        "UpdatedBy": str(owner.user_id), "DeletedAt": None,
    }])
    detail = service.get(owner, related.event_id)
    assert detail is not None
    assert len(detail.conflicts) == 1
    assert detail.conflicts[0]["RelatedEventID"] == str(related.event_id)


def test_material_event_patch_requests_client_follow_up_and_calendar_projection() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    service = EventService(repo)
    created = service.create(owner, EventCreate(client_id=client_id, title="Fictional ceremony", start_datetime_utc=datetime(2026, 8, 8, 10, tzinfo=UTC),
                              end_datetime_utc=datetime(2026, 8, 8, 11, tzinfo=UTC), timezone="Asia/Kolkata", location="Fictional locality",
                              lifecycle_status=EventLifecycleStatus.CONFIRMED, client_confirmation_status="CONFIRMED"), request_id=uuid4())
    updated = service.update(owner, created.event_id, {"StartDateTimeUTC": "2026-08-08T10:30:00+00:00"}, expected_version=1, request_id=uuid4())
    assert updated.version == 2
    row = repo.get_row("Events", created.event_id)
    assert row["ClientConfirmationStatus"] == "NEEDS_FOLLOW_UP"
    assert row["CalendarProjectionRequired"] is True
    archive_event(created.event_id, uuid4(), 2, session(owner), "csrf", service)
    assert repo.get_row("Events", created.event_id)["DeletedAt"]


def test_confirmed_event_mutations_trigger_conflict_recalculation_without_mutating_from_the_ui() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id

    class SpyConflictService:
        def __init__(self) -> None:
            self.requests: list[UUID] = []

        def recalculate(self, user, *, request_id: UUID, now=None):
            self.requests.append(request_id)
            return {"evaluatedEvents": 0, "activeConflicts": 0, "materializedChanges": 0}

    spy = SpyConflictService()
    service = EventService(repo, conflict_service=spy)
    created = service.create(owner, EventCreate(client_id=client_id, title="Fictional confirmed ceremony",
        start_datetime_utc=datetime(2026, 8, 8, 10, tzinfo=UTC), end_datetime_utc=datetime(2026, 8, 8, 11, tzinfo=UTC),
        timezone="Asia/Kolkata", location="Fictional locality", lifecycle_status=EventLifecycleStatus.CONFIRMED), request_id=uuid4())
    service.update(owner, created.event_id, {"StartDateTimeUTC": "2026-08-08T10:30:00+00:00"},
                   expected_version=1, request_id=uuid4())
    assert len(spy.requests) == 2


def test_confirmed_event_result_reflects_post_recalculation_authoritative_state() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id

    class MaterializingConflictService:
        def recalculate(self, user, *, request_id: UUID, now=None):
            row = repo.list_rows("Events")[0]
            repo.apply(MutationRequest(
                request_id=uuid4(), user_id=user.user_id, user_email=user.email,
                action="fixture.materialize-risk", entity_type="Events", entity_id=UUID(row["EventID"]),
                operation="UPDATE", record={"ReadinessStatus": "AT_RISK", "ReadinessReasonJSON": [{
                    "code": "OPEN_CRITICAL_OPERATIONAL_CONFLICT", "explanation": "Fictional risk requires review.",
                }]}, expected_version=int(row["Version"]),
            ))
            return {"evaluatedEvents": 1, "activeConflicts": 1, "materializedChanges": 1}

    result = EventService(repo, conflict_service=MaterializingConflictService()).create(owner, EventCreate(
        client_id=client_id, title="Fictional confirmed ceremony", start_datetime_utc=datetime(2026, 8, 8, 10, tzinfo=UTC),
        end_datetime_utc=datetime(2026, 8, 8, 11, tzinfo=UTC), timezone="Asia/Kolkata", location="Fictional locality",
        lifecycle_status=EventLifecycleStatus.CONFIRMED, client_confirmation_status="CONFIRMED"), request_id=uuid4())

    assert result.version == 2
    assert result.readiness_status.value == "AT_RISK"
    assert result.readiness_reasons[0]["code"] == "OPEN_CRITICAL_OPERATIONAL_CONFLICT"


def test_event_patch_api_does_not_accept_derived_fields() -> None:
    assert "readinessStatus" not in EventPatch.model_fields


def test_event_type_id_patch_is_authoritative_and_validated() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    event_types = EventTypeService(repo)
    first_type = event_types.create(owner, EventTypeCreate(name="Fictional Homam", record_state="ACTIVE"), request_id=uuid4()).event_type_id
    second_type = event_types.create(owner, EventTypeCreate(name="Fictional Puja", record_state="ACTIVE"), request_id=uuid4()).event_type_id
    service = EventService(repo)
    created = service.create(owner, EventCreate(client_id=client_id, event_type_id=first_type, title="Fictional ceremony",
                              start_datetime_utc=datetime(2026, 8, 8, 10, tzinfo=UTC), end_datetime_utc=datetime(2026, 8, 8, 11, tzinfo=UTC),
                              timezone="Asia/Kolkata", lifecycle_status=EventLifecycleStatus.TENTATIVE), request_id=uuid4())
    patch = EventPatch.model_validate({"eventTypeId": str(second_type), "timezone": "Asia/Kolkata"})
    service.update(owner, created.event_id, patch.to_patch(), expected_version=1, request_id=uuid4())
    assert repo.get_row("Events", created.event_id)["EventTypeID"] == str(second_type)
    assert repo.get_row("Events", created.event_id)["Timezone"] == "Asia/Kolkata"
    with pytest.raises(KeyError):
        service.update(owner, created.event_id, {"EventTypeID": str(uuid4())}, expected_version=2, request_id=uuid4())


def test_confirmed_event_requires_duration_and_location_decision() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    with pytest.raises(ValueError, match="valid end time"):
        EventService(repo).create(owner, EventCreate(client_id=client_id, title="Fictional ceremony",
            start_datetime_utc=datetime(2026, 8, 8, 10, tzinfo=UTC), timezone="Asia/Kolkata",
            lifecycle_status=EventLifecycleStatus.CONFIRMED), request_id=uuid4())
    with pytest.raises(ValueError, match="location"):
        EventService(repo).create(owner, EventCreate(client_id=client_id, title="Fictional ceremony",
            start_datetime_utc=datetime(2026, 8, 8, 10, tzinfo=UTC), end_datetime_utc=datetime(2026, 8, 8, 11, tzinfo=UTC),
            timezone="Asia/Kolkata", lifecycle_status=EventLifecycleStatus.CONFIRMED), request_id=uuid4())
    tentative = EventService(repo).create(owner, EventCreate(client_id=client_id, title="Fictional ceremony",
        start_datetime_utc=datetime(2026, 8, 8, 10, tzinfo=UTC), timezone="Asia/Kolkata",
        lifecycle_status=EventLifecycleStatus.TENTATIVE), request_id=uuid4())
    with pytest.raises(ValueError, match="valid end time"):
        EventService(repo).update(owner, tentative.event_id, {"LifecycleStatus": "CONFIRMED"}, expected_version=1, request_id=uuid4())


def test_event_create_retry_replays_without_reapplying_calendar_queue() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    service = EventService(repo)
    request_id = uuid4()
    data = EventCreate(client_id=client_id, title="Fictional projected ceremony",
                       start_datetime_utc=datetime(2026, 8, 8, 10, tzinfo=UTC),
                       end_datetime_utc=datetime(2026, 8, 8, 11, tzinfo=UTC), timezone="Asia/Kolkata",
                       location="Fictional locality", lifecycle_status=EventLifecycleStatus.CONFIRMED,
                       client_confirmation_status="CONFIRMED", calendar_projection_required=True)
    first = service.create(owner, data, request_id=request_id)
    replay = service.create(owner, data, request_id=request_id)
    assert first.event_id == replay.event_id and replay.replayed is True
    assert len(repo.list_rows("CalendarSyncQueue")) == 1


def test_material_event_change_reuses_existing_synced_calendar_queue_row() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    service = EventService(repo)
    created = service.create(owner, EventCreate(client_id=client_id, title="Fictional projected event", start_datetime_utc=datetime(2026, 8, 8, 10, tzinfo=UTC), end_datetime_utc=datetime(2026, 8, 8, 11, tzinfo=UTC), timezone="Asia/Kolkata", location="Fictional locality", lifecycle_status=EventLifecycleStatus.CONFIRMED, client_confirmation_status="CONFIRMED", calendar_projection_required=True), request_id=uuid4())
    queued = repo.list_rows("CalendarSyncQueue")[0]
    repo.apply(MutationRequest(request_id=uuid4(), action="seed.calendar.synced", entity_type="CalendarSyncQueue", entity_id=UUID(queued["QueueID"]), operation="UPDATE", record={"Status": "SYNCED"}, expected_version=queued["Version"]))

    service.update(owner, created.event_id, {"StartDateTimeUTC": "2026-08-08T10:30:00+00:00"}, expected_version=1, request_id=uuid4())
    rows = repo.list_rows("CalendarSyncQueue")
    assert len(rows) == 1
    assert rows[0]["QueueID"] == queued["QueueID"] and rows[0]["Status"] == "PENDING"


def test_event_update_rejects_non_positive_duration() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    service = EventService(repo)
    created = service.create(owner, EventCreate(client_id=client_id, title="Fictional ceremony",
        start_datetime_utc=datetime(2026, 8, 8, 10, tzinfo=UTC), end_datetime_utc=datetime(2026, 8, 8, 11, tzinfo=UTC),
        timezone="Asia/Kolkata", location="Fictional locality", lifecycle_status=EventLifecycleStatus.CONFIRMED), request_id=uuid4())
    with pytest.raises(ValueError, match="after event start"):
        service.update(owner, created.event_id, {"StartDateTimeUTC": "2026-08-08T11:00:00+00:00"}, expected_version=1, request_id=uuid4())
