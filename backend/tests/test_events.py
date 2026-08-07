from datetime import UTC, datetime, timedelta
from uuid import uuid4

from app.api.events import EventInput, create_event, get_event, list_events
from app.auth.models import ApplicationUser, AuthenticatedSession, SessionClaims
from app.models.enums import EventLifecycleStatus, Role
from app.repositories.transactional import TransactionalInMemorySheetsRepository
from app.services.clients import ClientCreationService
from app.services.event_types import EventTypeCreate, EventTypeService
from app.services.events import EventCreate, EventService
from app.tests_support import client_create_input


def admin() -> ApplicationUser:
    return ApplicationUser(user_id=uuid4(), google_subject="admin", email="admin@example.test", display_name="Fictional Admin", role=Role.ADMIN)


def session(user: ApplicationUser) -> AuthenticatedSession:
    now = datetime.now(UTC)
    return AuthenticatedSession(claims=SessionClaims(session_id="fixture", user_id=user.user_id, google_subject=user.google_subject,
                             role=user.role, csrf_token="csrf", issued_at=now, expires_at=now + timedelta(hours=1)), user=user)


def test_event_create_derives_explainable_readiness_and_persists_provenance() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    event_type_id = EventTypeService(repo).create(owner, EventTypeCreate(name="Fictional Homam", record_state="ACTIVE"), request_id=uuid4()).event_type_id
    service = EventService(repo)
    result = service.create(owner, EventCreate(client_id=client_id, event_type_id=event_type_id, title="Fictional ceremony",
                              start_datetime_utc=datetime(2026, 8, 8, 10, tzinfo=UTC), end_datetime_utc=datetime(2026, 8, 8, 11, tzinfo=UTC),
                              timezone="Asia/Kolkata", lifecycle_status=EventLifecycleStatus.CONFIRMED), request_id=uuid4())
    assert result.readiness_status.value == "INCOMPLETE"
    assert any(reason["code"] == "LOCATION_PENDING" for reason in result.readiness_reasons)
    row = repo.get_row("Events", result.event_id)
    assert row["OccurrenceSource"] == "MANUAL" and row["ReadinessReasonJSON"]


def test_event_api_create_list_and_detail_routes_use_service() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    service = EventService(repo)
    payload = EventInput.model_validate({"clientId": str(client_id), "title": "Fictional ceremony", "startDateTimeUtc": "2026-08-08T10:00:00Z",
                                         "endDateTimeUtc": "2026-08-08T11:00:00Z", "timezone": "Asia/Kolkata", "lifecycleStatus": "TENTATIVE"})
    result = create_event(payload, uuid4(), session(owner), "csrf", service)
    assert result.version == 1
    assert list_events(session(owner), service)[0]["EventID"] == str(result.event_id)
    assert get_event(result.event_id, session(owner), service).event["Title"] == "Fictional ceremony"
