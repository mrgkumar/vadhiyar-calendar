from uuid import uuid4

import pytest

from app.auth.models import ApplicationUser
from app.domain.entities import ClientCreateInput
from app.migration.service import LegacyMigrationService
from app.models.enums import Role
from app.repositories.transactional import TransactionalInMemorySheetsRepository
from app.services.clients import ClientCreationService


def admin() -> ApplicationUser:
    return ApplicationUser(user_id=uuid4(), google_subject="migration", email="migration@example.test", display_name="Fictional Migration Operator", role=Role.ADMIN)


def test_migration_apply_is_admin_only_at_service_boundary() -> None:
    service = LegacyMigrationService(TransactionalInMemorySheetsRepository())
    assistant = admin().model_copy(update={"role": Role.ASSISTANT})
    with pytest.raises(PermissionError, match="administrators"):
        service.apply(assistant, {"clients": [{"displayName": "Fictional Family"}]}, request_id=uuid4())


def test_migration_preview_is_non_mutating_and_apply_quarantines_incomplete_rows() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    source = {"clients": [
        {"displayName": "Fictional Complete", "recordState": "ACTIVE", "contacts": [{"contactType": "PHONE", "contactValue": "9876543210", "isPrimary": True, "whatsAppEnabled": True}]},
        {"displayName": "Fictional Incomplete", "recordState": "INCOMPLETE", "contacts": []},
    ], "colleagues": [{"displayName": "Fictional Purohit", "recordState": "ACTIVE"}]}
    service = LegacyMigrationService(repo)
    preview = service.preview(source)
    assert preview.clients_ready == 1 and preview.incomplete_for_review == 1
    assert not repo.list_rows("Clients") and not repo.list_rows("IntakeRequests")
    applied = service.apply(owner, source, request_id=uuid4())
    assert applied.clients_written == 1 and applied.colleagues_written == 1 and applied.intake_rows_written == 1
    assert len(repo.list_rows("Clients")) == 1 and len(repo.list_rows("IntakeRequests")) == 1


def test_migration_applies_ready_events_and_series_and_quarantines_invalid_rows() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_request = ClientCreationService(repo).create(ClientCreateInput.model_validate({"display_name": "Fictional Event Family", "record_state": "ACTIVE", "contacts": [{"contact_type": "PHONE", "contact_value": "9876543211", "is_primary": True, "whatsapp_enabled": True}]}), request_id=uuid4(), user_id=owner.user_id, user_email=owner.email)
    source = {"events": [{"clientId": str(client_request.client_id), "title": "Fictional ceremony", "startDateTimeUtc": "2026-08-15T04:30:00Z", "timezone": "Asia/Kolkata", "lifecycleStatus": "TENTATIVE"}], "series": [{"clientId": str(client_request.client_id), "title": "Fictional monthly series", "recurrenceMode": "GREGORIAN_MONTHLY_DAY", "startDate": "2026-08-01", "defaultStartTime": "10:00:00"}, {"title": "Incomplete series"}]}
    service = LegacyMigrationService(repo)
    preview = service.preview(source)
    assert preview.events_ready == 1 and preview.series_ready == 1
    applied = service.apply(owner, source, request_id=uuid4())
    assert applied.events_written == 1 and applied.series_written == 1 and applied.intake_rows_written == 1
    assert len(repo.list_rows("Events")) == 1 and len(repo.list_rows("EventSeries")) == 1


def test_migration_duplicate_phone_is_visible_and_quarantined() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    source = {"clients": [
        {"displayName": "Fictional First", "recordState": "ACTIVE", "contacts": [{"contactType": "PHONE", "contactValue": "+91 9876543212", "isPrimary": True}]},
        {"displayName": "Fictional Duplicate", "recordState": "ACTIVE", "contacts": [{"contactType": "PHONE", "contactValue": "+91 9876543212", "isPrimary": True}]},
    ]}
    service = LegacyMigrationService(repo)
    preview = service.preview(source)
    assert preview.clients_ready == 1
    assert any(issue.code == "DUPLICATE" and "duplicate" in issue.explanation for issue in preview.issues)
    applied = service.apply(owner, source, request_id=uuid4())
    assert applied.clients_written == 1 and applied.intake_rows_written == 1
    assert len(repo.list_rows("Clients")) == 1 and len(repo.list_rows("IntakeRequests")) == 1


def test_migration_preserves_string_false_event_flags() -> None:
    service = LegacyMigrationService(TransactionalInMemorySheetsRepository())
    event = service._event({"clientId": str(uuid4()), "title": "Fictional imported event", "startDateTimeUtc": "2026-08-15T04:30:00Z",
        "timezone": "Asia/Kolkata", "locationPending": "FALSE", "calendarProjectionRequired": "FALSE"})
    assert event.location_pending is False
    assert event.calendar_projection_required is False
