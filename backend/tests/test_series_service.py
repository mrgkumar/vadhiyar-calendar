from datetime import UTC, date, datetime, time
from uuid import UUID, uuid4
import inspect

from app.auth.models import ApplicationUser
from app.models.enums import RecurrenceMode, Role, SeriesHealthStatus
from app.repositories.transactional import MutationRequest, TransactionalInMemorySheetsRepository
from app.services.clients import ClientCreationService
from app.services.series import EventSeriesCreate, SeriesService
from app.api import series as series_api
from app.tests_support import client_create_input


def admin() -> ApplicationUser:
    return ApplicationUser(user_id=uuid4(), google_subject="admin", email="admin@example.test", display_name="Fictional Admin", role=Role.ADMIN)


def test_series_management_reads_are_admin_only() -> None:
    assert inspect.signature(series_api.list_series).parameters["session"].default.dependency is series_api.require_admin_session
    assert inspect.signature(series_api.series_health).parameters["session"].default.dependency is series_api.require_admin_session


def test_panchangam_preview_writes_zero_and_source_driven_series_generates_idempotently() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    service = SeriesService(repo)
    source = [{"gregorianDate": "2026-08-08", "timezone": "Asia/Kolkata", "isAmavasya": True,
               "sourceLabel": "Fictional Panchangam", "sourceVersion": "2026-v1", "verified": True}]
    preview = service.import_panchangam(owner, source, apply=False, request_id=uuid4())
    assert preview.written == 0 and not repo.list_rows("PanchangamDates")
    applied = service.import_panchangam(owner, source, apply=True, request_id=uuid4())
    assert applied.written == 1
    series = service.create_series(owner, EventSeriesCreate(client_id=client_id, title="Fictional Amavasya", recurrence_mode=RecurrenceMode.PANCHANGAM_AMAVASYA,
        start_date=date(2026, 8, 1), end_date=date(2026, 8, 31), default_start_time=time(10)), request_id=uuid4())
    generation_request = uuid4()
    result = service.generate(owner, series.series_id, request_id=generation_request, now=datetime(2026, 8, 1, tzinfo=UTC))
    assert result.generated == 1 and result.health_status is SeriesHealthStatus.WARNING
    generated_event = repo.list_rows("Events")[0]
    assert generated_event["StartDateTimeUTC"] == "2026-08-08T04:30:00+00:00"
    assert generated_event["Timezone"] == "Asia/Kolkata"
    retry = service.generate(owner, series.series_id, request_id=generation_request, now=datetime(2026, 8, 2, tzinfo=UTC))
    assert retry.replayed is True and len(repo.list_rows("Events")) == 1


def test_generated_occurrence_override_is_preserved() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    service = SeriesService(repo)
    series = service.create_series(owner, EventSeriesCreate(client_id=client_id, title="Fictional monthly", recurrence_mode=RecurrenceMode.GREGORIAN_MONTHLY_DAY,
        recurrence_config={"day": 8}, start_date=date(2026, 8, 1), end_date=date(2026, 9, 30), default_start_time=time(10)), request_id=uuid4())
    service.generate(owner, series.series_id, request_id=uuid4(), now=datetime(2026, 8, 1, tzinfo=UTC))
    event = repo.list_rows("Events")[0]
    repo.apply(MutationRequest(request_id=uuid4(), user_id=owner.user_id, user_email=owner.email,
        action="test.override", entity_type="Events", entity_id=UUID(event["EventID"]), operation="UPDATE", record={"OccurrenceOverride": True, "StartDateTimeUTC": "2026-08-08T12:00:00+00:00"}, expected_version=1))
    regenerated = service.generate(owner, series.series_id, request_id=uuid4(), now=datetime(2026, 8, 2, tzinfo=UTC))
    assert regenerated.preserved_overrides == 1
    assert repo.get_row("Events", UUID(event["EventID"]))["StartDateTimeUTC"] == "2026-08-08T12:00:00+00:00"
