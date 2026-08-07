from uuid import uuid4

from app.auth.models import ApplicationUser
from app.migration.service import LegacyMigrationService
from app.models.enums import Role
from app.repositories.transactional import TransactionalInMemorySheetsRepository


def admin() -> ApplicationUser:
    return ApplicationUser(user_id=uuid4(), google_subject="migration", email="migration@example.test", display_name="Fictional Migration Operator", role=Role.ADMIN)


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
