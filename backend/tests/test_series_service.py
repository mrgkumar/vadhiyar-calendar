from datetime import UTC, date, datetime, time
from uuid import UUID, uuid4
import inspect
import pytest

from app.auth.models import ApplicationUser
from app.models.enums import RecurrenceMode, Role, SeriesHealthStatus
from app.repositories.transactional import IdempotencyConflict, MutationRequest, TransactionalInMemorySheetsRepository
from app.services.clients import ClientCreationService
from app.services.series import EventSeriesCreate, ReconciliationRequiredError, SeriesService, SeriesServiceUnavailable, UnavailableSeriesService
from app.api import series as series_api
from app.tests_support import client_create_input


def admin() -> ApplicationUser:
    return ApplicationUser(user_id=uuid4(), google_subject="admin", email="admin@example.test", display_name="Fictional Admin", role=Role.ADMIN)


def assistant() -> ApplicationUser:
    return ApplicationUser(user_id=uuid4(), google_subject="assistant", email="assistant@example.test", display_name="Fictional Assistant", role=Role.ASSISTANT)


def test_series_management_reads_are_admin_only() -> None:
    assert inspect.signature(series_api.list_series).parameters["session"].default.dependency is series_api.require_admin_session
    assert inspect.signature(series_api.series_health).parameters["session"].default.dependency is series_api.require_admin_session


def test_series_mutations_are_admin_only_at_service_boundary() -> None:
    repo = TransactionalInMemorySheetsRepository()
    service = SeriesService(repo)
    with pytest.raises(PermissionError, match="administrators"):
        service.import_panchangam(assistant(), [], apply=False, request_id=uuid4())

    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    data = EventSeriesCreate(client_id=client_id, title="Fictional protected series",
        recurrence_mode=RecurrenceMode.GREGORIAN_ANNUAL_DATE, start_date=date(2026, 8, 1), default_start_time=time(10))
    with pytest.raises(PermissionError, match="administrators"):
        service.create_series(assistant(), data, request_id=uuid4())


def test_unavailable_series_reads_fail_closed() -> None:
    service = UnavailableSeriesService()
    with pytest.raises(SeriesServiceUnavailable):
        service.list_series(admin())
    with pytest.raises(SeriesServiceUnavailable):
        service.get_series(admin(), uuid4())
    with pytest.raises(SeriesServiceUnavailable):
        service.health(uuid4())
    with pytest.raises(SeriesServiceUnavailable):
        service.preview_reconciliation(uuid4(), {})
    with pytest.raises(SeriesServiceUnavailable):
        service.reconcile(admin(), uuid4(), {}, expected_version=1, preview_fingerprint="0" * 64, approved=True, request_id=uuid4())


def test_series_reads_are_service_owned_and_hide_archived_rows() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    service = SeriesService(repo)
    created = service.create_series(owner, EventSeriesCreate(client_id=client_id, title="Fictional listed series",
        recurrence_mode=RecurrenceMode.GREGORIAN_ANNUAL_DATE, start_date=date(2026, 8, 1), default_start_time=time(10)), request_id=uuid4())

    listed = service.list_series(owner)
    assert [row["EventSeriesID"] for row in listed] == [str(created.series_id)]
    assert service.get_series(owner, created.series_id)["EventSeriesID"] == str(created.series_id)
    health = service.health(created.series_id)
    assert health["seriesId"] == str(created.series_id)
    assert health["healthStatus"] == SeriesHealthStatus.NOT_EVALUATED.value

    repo.apply(MutationRequest(request_id=uuid4(), action="fixture.archive-series", entity_type="EventSeries",
        entity_id=created.series_id, operation="DELETE", record={}, expected_version=1))
    assert service.list_series(owner) == []
    with pytest.raises(KeyError):
        service.health(created.series_id)
    assert service.get_series(owner, created.series_id) is None


def test_series_create_retry_replays_after_parent_validation_has_become_stale() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    service = SeriesService(repo)
    request_id = uuid4()
    data = EventSeriesCreate(client_id=client_id, title="Fictional retry series", recurrence_mode=RecurrenceMode.GREGORIAN_ANNUAL_DATE,
                             recurrence_config={"month": 8, "day": 8}, start_date=date(2026, 8, 1), default_start_time=time(10))
    first = service.create_series(owner, data, request_id=request_id)
    repo.apply(MutationRequest(request_id=uuid4(), action="fixture.archive-client", entity_type="Clients", entity_id=client_id,
                               operation="DELETE", record={}, expected_version=1))
    replay = service.create_series(owner, data, request_id=request_id)
    assert replay.series_id == first.series_id and replay.replayed is True


def test_series_create_rejects_archived_client_and_event_type_references() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    service = SeriesService(repo)
    data = EventSeriesCreate(client_id=client_id, title="Fictional archived-reference series",
        recurrence_mode=RecurrenceMode.GREGORIAN_ANNUAL_DATE, start_date=date(2026, 8, 1), default_start_time=time(10))
    repo.apply(MutationRequest(request_id=uuid4(), action="fixture.archive-client", entity_type="Clients", entity_id=client_id,
        operation="DELETE", record={}, expected_version=1))
    with pytest.raises(KeyError):
        service.create_series(owner, data, request_id=uuid4())

    active_client = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    event_type_id = uuid4()
    repo.append_rows("EventTypes", [{"EventTypeID": str(event_type_id), "Name": "Fictional archived type",
        "DefaultDurationMinutes": 60, "DefaultPreparationNote": None, "DefaultRequirements": None,
        "RecordState": "ARCHIVED", "SortOrder": 0, "Version": 1, "CreatedAt": "2026-01-01T00:00:00+00:00",
        "CreatedBy": str(owner.user_id), "UpdatedAt": "2026-01-01T00:00:00+00:00", "UpdatedBy": str(owner.user_id), "DeletedAt": None}])
    archived_type_data = data.model_copy(update={"client_id": active_client, "event_type_id": event_type_id})
    with pytest.raises(KeyError):
        service.create_series(owner, archived_type_data, request_id=uuid4())


def test_panchangam_preview_writes_zero_and_source_driven_series_generates_idempotently() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    service = SeriesService(repo)
    source = [{"gregorianDate": "2026-08-08", "timezone": "Asia/Kolkata", "isAmavasya": True,
               "sourceLabel": "Fictional Panchangam", "sourceVersion": "2026-v1", "panchangamProfileId": "fictional-thanjavur-vakya", "calendarTradition": "VAKYA", "sourceRevision": "fictional-revision", "verified": True}]
    preview = service.import_panchangam(owner, source, apply=False, request_id=uuid4())
    assert preview.written == 0 and not repo.list_rows("PanchangamDates")
    applied = service.import_panchangam(owner, source, apply=True, request_id=uuid4())
    assert applied.written == 1
    series = service.create_series(owner, EventSeriesCreate(client_id=client_id, title="Fictional Amavasya", recurrence_mode=RecurrenceMode.PANCHANGAM_AMAVASYA,
        start_date=date(2026, 8, 1), end_date=date(2026, 8, 31), default_start_time=time(10)), request_id=uuid4())
    generation_request = uuid4()
    result = service.generate(owner, series.series_id, request_id=generation_request, now=datetime(2026, 8, 1, tzinfo=UTC))
    assert result.generated == 1 and result.health_status is SeriesHealthStatus.WARNING
    assert result.generation_horizon_date == date(2026, 8, 8)
    assert repo.get_row("EventSeries", series.series_id)["GenerationHorizonDate"] == "2026-08-08"
    generated_event = repo.list_rows("Events")[0]
    assert generated_event["StartDateTimeUTC"] == "2026-08-08T04:30:00+00:00"
    assert generated_event["Timezone"] == "Asia/Kolkata"
    retry = service.generate(owner, series.series_id, request_id=generation_request, now=datetime(2026, 8, 2, tzinfo=UTC))
    assert retry.replayed is True and len(repo.list_rows("Events")) == 1


def test_panchangam_import_accepts_vakya_adapter_sheet_rows() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    service = SeriesService(repo)
    source = [{
        "PanchangamDateID": "vakya-v24.12.0-fictional-2027-07-18",
        "GregorianDate": "2027-07-18",
        "Timezone": "Asia/Kolkata",
        "PanchangamProfileID": "vakya-thanjavur",
        "CalendarTradition": "VAKYA",
        "Vara": "SUNDAY",
        "Masa": "",
        "Paksha": "SHUKLA",
        "Tithi": "SHUKLA_PANCHAMI",
        "TithiStartLocal": "2027-07-18T06:02:00+05:30",
        "TithiEndLocal": "2027-07-18T21:58:00+05:30",
        "Nakshatra": "ROHINI",
        "NakshatraStartLocal": "2027-07-17T10:21:00+05:30",
        "NakshatraEndLocal": "2027-07-18T12:46:00+05:30",
        "Yoga": "VAIDHRITI",
        "Karana": "VISHTI",
        "IsAmavasya": False,
        "SourceLabel": "Vakya Panchangam",
        "SourceVersion": "v24.12.0",
        "SourceRevision": "fictional-revision",
        "SunriseLocal": "06:02",
        "SunsetLocal": "18:48",
        "PanchangamDayStartLocal": "2027-07-18T06:02:00+05:30",
        "PanchangamDayEndLocal": "2027-07-19T06:02:00+05:30",
        "SourceWarningJSON": "[]",
        "BoundaryAuditJSON": "{}",
        "Verified": False,
    }]

    preview = service.import_panchangam(owner, source, apply=False, request_id=uuid4())
    assert preview.accepted == 1 and preview.written == 0
    applied = service.import_panchangam(owner, source, apply=True, request_id=uuid4())
    assert applied.written == 1
    row = repo.list_rows("PanchangamDates")[0]
    assert row["Timezone"] == "Asia/Kolkata"
    assert row["PanchangamProfileID"] == "vakya-thanjavur"
    assert row["CalendarTradition"] == "VAKYA"
    assert row["SourceRevision"] == "fictional-revision"
    assert row["SunriseLocal"] == "06:02"
    assert row["SunsetLocal"] == "18:48"
    assert row["Tithi"] == "SHUKLA_PANCHAMI"
    assert row["Nakshatra"] == "ROHINI"


def test_panchangam_import_rejects_missing_profile_metadata() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    service = SeriesService(repo)
    source = [{"gregorianDate": "2027-07-18", "sourceLabel": "Vakya Panchangam", "sourceVersion": "v24.12.0", "verified": False}]

    preview = service.import_panchangam(owner, source, apply=False, request_id=uuid4())
    assert preview.accepted == 0 and any("PanchangamProfileID" in warning for warning in preview.warnings)


def test_panchangam_import_reports_source_gaps_and_horizon_and_audits_apply() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    service = SeriesService(repo)
    source = [
        {"gregorianDate": "2027-07-18", "timezone": "Asia/Kolkata", "sourceLabel": "Vakya Panchangam", "sourceVersion": "v24.12.0", "panchangamProfileId": "vakya-thanjavur", "calendarTradition": "VAKYA", "sourceRevision": "fictional-revision", "verified": False},
        {"gregorianDate": "2027-07-20", "timezone": "Asia/Kolkata", "sourceLabel": "Vakya Panchangam", "sourceVersion": "v24.12.0", "panchangamProfileId": "vakya-thanjavur", "calendarTradition": "VAKYA", "sourceRevision": "fictional-revision", "verified": False},
    ]
    request_id = uuid4()
    preview = service.import_panchangam(owner, source, apply=False, request_id=request_id, now=datetime(2027, 7, 18, tzinfo=UTC))
    assert preview.written == 0
    assert any("PANCHANGAM_SOURCE_GAP" in warning for warning in preview.warnings)
    assert any("PANCHANGAM_SOURCE_COVERAGE_END_BEFORE_HORIZON" in warning for warning in preview.warnings)
    assert repo.list_rows("AuditLog") == []
    applied = service.import_panchangam(owner, source, apply=True, request_id=uuid4(), now=datetime(2027, 7, 18, tzinfo=UTC))
    assert applied.written == 2
    assert any(row["Action"] == "panchangam.import" for row in repo.list_rows("AuditLog"))


def test_panchangam_source_reconciliation_preview_is_read_only_and_fingerprinted() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    service = SeriesService(repo)
    source = [{"gregorianDate": "2027-07-18", "timezone": "Asia/Kolkata", "tithi": "AMAVASYA",
               "sourceLabel": "Fictional Panchangam", "sourceVersion": "2027-v1", "panchangamProfileId": "vakya-thanjavur",
               "calendarTradition": "VAKYA", "sourceRevision": "fictional-revision", "verified": True}]
    service.import_panchangam(owner, source, apply=True, request_id=uuid4())
    before_rows = [dict(row) for row in repo.list_rows("PanchangamDates")]
    before_audit = [dict(row) for row in repo.list_rows("AuditLog")]

    preview = service.preview_panchangam_reconciliation(owner, [{**source[0], "tithi": "ROHINI"}])

    assert preview.requires_approval is True
    assert len(preview.updates) == 1
    assert preview.additions == []
    assert preview.removals == []
    assert len(preview.fingerprint) == 64
    assert repo.list_rows("PanchangamDates") == before_rows
    assert repo.list_rows("AuditLog") == before_audit


def test_panchangam_import_deduplicates_new_retries_and_generation_uses_one_source_row_per_date() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    service = SeriesService(repo)
    source = [{"gregorianDate": "2026-08-08", "timezone": "Asia/Kolkata", "isAmavasya": True, "sourceLabel": "Fictional Panchangam", "sourceVersion": "2026-v1", "panchangamProfileId": "fictional-thanjavur-vakya", "calendarTradition": "VAKYA", "sourceRevision": "fictional-revision", "verified": True}]
    request_id = uuid4()
    first = service.import_panchangam(owner, source, apply=True, request_id=request_id)
    replay = service.import_panchangam(owner, source, apply=True, request_id=request_id)
    duplicate = service.import_panchangam(owner, source, apply=True, request_id=uuid4())
    assert first.written == 1 and replay.written == 1 and duplicate.written == 0
    assert any("already exists" in warning for warning in duplicate.warnings)
    repo.append_rows("PanchangamDates", [{**repo.list_rows("PanchangamDates")[0], "PanchangamDateID": str(uuid4()), "SourceVersion": "2026-v2"}])
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    series = service.create_series(owner, EventSeriesCreate(client_id=client_id, title="Fictional Amavasya", recurrence_mode=RecurrenceMode.PANCHANGAM_AMAVASYA, start_date=date(2026, 8, 1), end_date=date(2026, 8, 31), default_start_time=time(10)), request_id=uuid4())
    result = service.generate(owner, series.series_id, request_id=uuid4(), now=datetime(2026, 8, 1, tzinfo=UTC))
    assert result.generated == 1


def test_panchangam_retry_validates_changed_curated_row() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    service = SeriesService(repo)
    request_id = uuid4()
    source = {"gregorianDate": "2026-08-08", "timezone": "Asia/Kolkata", "isAmavasya": True,
              "sourceLabel": "Fictional Panchangam", "sourceVersion": "2026-v1", "panchangamProfileId": "fictional-thanjavur-vakya", "calendarTradition": "VAKYA", "sourceRevision": "fictional-revision", "verified": True}
    first = service.import_panchangam(owner, [source], apply=True, request_id=request_id)
    replay = service.import_panchangam(owner, [source], apply=True, request_id=request_id)
    assert first.written == replay.written == 1
    with pytest.raises(IdempotencyConflict):
        service.import_panchangam(owner, [{**source, "isAmavasya": False}], apply=True, request_id=request_id)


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


def test_non_overridden_generated_occurrence_follows_updated_series_time() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    service = SeriesService(repo)
    created = service.create_series(owner, EventSeriesCreate(client_id=client_id, title="Fictional time-following series", recurrence_mode=RecurrenceMode.GREGORIAN_MONTHLY_DAY,
        recurrence_config={"day": 8}, start_date=date(2026, 8, 1), end_date=date(2026, 8, 31), default_start_time=time(10)), request_id=uuid4())
    service.generate(owner, created.series_id, request_id=uuid4(), now=datetime(2026, 8, 1, tzinfo=UTC))
    event = repo.list_rows("Events")[0]
    series_row = repo.get_row("EventSeries", created.series_id)
    repo.apply(MutationRequest(request_id=uuid4(), action="fixture.series-time-change", entity_type="EventSeries", entity_id=created.series_id,
        operation="UPDATE", record={"DefaultStartTime": "11:00:00"}, expected_version=series_row["Version"]))

    service.generate(owner, created.series_id, request_id=uuid4(), now=datetime(2026, 8, 2, tzinfo=UTC))
    updated = repo.get_row("Events", UUID(event["EventID"]))
    assert updated["StartDateTimeUTC"] == "2026-08-08T05:30:00+00:00"


def test_completed_generated_occurrence_is_not_rewritten_by_regeneration() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    service = SeriesService(repo)
    created = service.create_series(owner, EventSeriesCreate(client_id=client_id, title="Fictional historical series", recurrence_mode=RecurrenceMode.GREGORIAN_MONTHLY_DAY,
        recurrence_config={"day": 8}, start_date=date(2026, 8, 1), end_date=date(2026, 8, 31), default_start_time=time(10)), request_id=uuid4())
    service.generate(owner, created.series_id, request_id=uuid4(), now=datetime(2026, 8, 1, tzinfo=UTC))
    event = repo.list_rows("Events")[0]
    repo.apply(MutationRequest(request_id=uuid4(), action="fixture.complete-event", entity_type="Events", entity_id=UUID(event["EventID"]),
        operation="UPDATE", record={"LifecycleStatus": "COMPLETED", "StartDateTimeUTC": "2026-08-08T04:30:00+00:00"}, expected_version=1))
    series_row = repo.get_row("EventSeries", created.series_id)
    repo.apply(MutationRequest(request_id=uuid4(), action="fixture.series-time-change", entity_type="EventSeries", entity_id=created.series_id,
        operation="UPDATE", record={"DefaultStartTime": "11:00:00"}, expected_version=series_row["Version"]))

    service.generate(owner, created.series_id, request_id=uuid4(), now=datetime(2026, 8, 2, tzinfo=UTC))
    assert repo.get_row("Events", UUID(event["EventID"]))["StartDateTimeUTC"] == "2026-08-08T04:30:00+00:00"


def test_reconciliation_preview_is_read_only_and_approval_archives_removed_occurrences() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    service = SeriesService(repo)
    created = service.create_series(owner, EventSeriesCreate(client_id=client_id, title="Fictional monthly", recurrence_mode=RecurrenceMode.GREGORIAN_MONTHLY_DAY,
        recurrence_config={"day": 8}, start_date=date(2026, 8, 1), end_date=date(2026, 9, 30), default_start_time=time(10)), request_id=uuid4())
    service.generate(owner, created.series_id, request_id=uuid4(), now=datetime(2026, 8, 1, tzinfo=UTC))
    before_events = repo.list_rows("Events")
    before_audit = repo.list_rows("AuditLog")
    before_changes = repo.list_rows("SyncChanges")
    preview = service.preview_reconciliation(created.series_id, {"endDate": "2026-08-31"})
    assert len(preview.removals) == 1
    assert repo.list_rows("Events") == before_events
    assert repo.list_rows("AuditLog") == before_audit
    assert repo.list_rows("SyncChanges") == before_changes
    with pytest.raises(ReconciliationRequiredError):
        service.reconcile(owner, created.series_id, {"endDate": "2026-08-31"}, expected_version=2,
                          preview_fingerprint="0" * 64, approved=True, request_id=uuid4())
    reconciliation_request = uuid4()
    result = service.reconcile(owner, created.series_id, {"endDate": "2026-08-31"}, expected_version=2,
                               preview_fingerprint=preview.fingerprint, approved=True, request_id=reconciliation_request)
    assert result.archived == 1
    assert repo.get_row("EventSeries", created.series_id)["EndDate"] == "2026-08-31"
    assert sum(1 for row in repo.list_rows("Events") if row.get("DeletedAt")) == 1
    replay = service.reconcile(owner, created.series_id, {"endDate": "2026-08-31"}, expected_version=2,
                               preview_fingerprint=preview.fingerprint, approved=True, request_id=reconciliation_request)
    assert replay.replayed is True
    assert sum(1 for row in repo.list_rows("Events") if row.get("DeletedAt")) == 1
    with pytest.raises(IdempotencyConflict):
        service.reconcile(owner, created.series_id, {"endDate": "2026-08-30"}, expected_version=2,
                          preview_fingerprint=preview.fingerprint, approved=True, request_id=reconciliation_request)
