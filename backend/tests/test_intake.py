from uuid import UUID, uuid4

from app.auth.models import ApplicationUser
from app.models.enums import IntakeStatus, Role
from app.repositories.transactional import TransactionalInMemorySheetsRepository
from app.services.intake import IntakeService


def admin() -> ApplicationUser:
    return ApplicationUser(user_id=uuid4(), google_subject="admin", email="admin@example.test", display_name="Fictional Admin", role=Role.ADMIN)


def test_intake_preview_is_zero_write_and_apply_quarantines_records() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    service = IntakeService(repo)
    source = [{"sourceResponseId": "fictional-1", "requestType": "NEW_CLIENT", "clientName": "Fictional Family"},
              {"sourceResponseId": "fictional-2", "requestType": "NOT_SUPPORTED"}]
    preview = service.import_records(owner, "fictional-form", source, apply=False, request_id=uuid4())
    assert preview.preview is True and preview.written == 0 and len(repo.list_rows("IntakeRequests")) == 0
    import_request = uuid4()
    applied = service.import_records(owner, "fictional-form", source, apply=True, request_id=import_request)
    retried = service.import_records(owner, "fictional-form", source, apply=True, request_id=import_request)
    assert applied.written == 1
    assert retried.written == 1
    assert repo.list_rows("IntakeRequests")[0]["IntakeStatus"] == IntakeStatus.NEW.value


def test_admin_can_review_reject_and_promote_intake_idempotently() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    service = IntakeService(repo)
    service.import_records(owner, "fictional-form", [{"sourceResponseId": "fictional-1", "requestType": "NEW_CLIENT"}], apply=True, request_id=uuid4())
    intake_id = UUID(repo.list_rows("IntakeRequests")[0]["IntakeRequestID"])
    reviewed = service.review(owner, intake_id, "REVIEW", {}, expected_version=1, request_id=uuid4())
    assert reviewed.status is IntakeStatus.IN_REVIEW
    promoted = service.review(owner, intake_id, "PROMOTE", {"displayName": "Fictional Family", "recordState": "ACTIVE",
        "contacts": [{"contact_type": "PHONE", "contact_value": "9876543210", "is_primary": True, "whatsapp_enabled": True}]},
        expected_version=2, request_id=uuid4())
    assert promoted.status is IntakeStatus.PROMOTED and repo.list_rows("Clients")
    assert repo.list_rows("IntakeRequests")[0]["PromotedEntityRefsJSON"]
