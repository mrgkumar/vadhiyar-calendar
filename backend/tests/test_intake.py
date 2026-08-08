from uuid import UUID, uuid4
from datetime import UTC, datetime, timedelta
import pytest

from fastapi import HTTPException
from app.api.intake import IntakeImportInput, import_intake
from app.auth.models import ApplicationUser, AuthenticatedSession, SessionClaims
from app.domain.entities import ClientCreateInput
from app.models.enums import IntakeStatus, Role
from app.repositories.transactional import IdempotencyConflict, TransactionalInMemorySheetsRepository
from app.services.clients import ClientCreationService
from app.services.intake import IntakeService


def admin() -> ApplicationUser:
    return ApplicationUser(user_id=uuid4(), google_subject="admin", email="admin@example.test", display_name="Fictional Admin", role=Role.ADMIN)


def assistant() -> ApplicationUser:
    return ApplicationUser(user_id=uuid4(), google_subject="assistant", email="assistant@example.test", display_name="Fictional Assistant", role=Role.ASSISTANT)


def session(user: ApplicationUser) -> AuthenticatedSession:
    now = datetime.now(UTC)
    return AuthenticatedSession(claims=SessionClaims(session_id="fixture", user_id=user.user_id,
        google_subject=user.google_subject, role=user.role, csrf_token="csrf",
        issued_at=now, expires_at=now + timedelta(hours=1)), user=user)


def test_intake_service_is_admin_only_at_service_boundary() -> None:
    repo = TransactionalInMemorySheetsRepository()
    service = IntakeService(repo)
    with pytest.raises(PermissionError, match="administrators"):
        service.list(assistant())
    with pytest.raises(PermissionError, match="administrators"):
        service.import_records(assistant(), "fictional-form", [], apply=False, request_id=uuid4())


def test_intake_api_maps_service_authorization_failure_to_forbidden() -> None:
    service = IntakeService(TransactionalInMemorySheetsRepository())
    with pytest.raises(HTTPException) as error:
        import_intake(IntakeImportInput.model_validate({"sourceId": "fictional-form"}), uuid4(), session(assistant()), "csrf", service)
    assert error.value.status_code == 403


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


def test_new_import_request_deduplicates_existing_and_in_batch_responses() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    service = IntakeService(repo)
    source = [{"sourceResponseId": "same", "requestType": "NEW_CLIENT", "clientName": "Fictional Family"},
              {"sourceResponseId": "same", "requestType": "NEW_CLIENT", "clientName": "Fictional Family"}]
    preview = service.import_records(owner, "fictional-form", source, apply=False, request_id=uuid4())
    assert preview.accepted == 1 and preview.written == 0
    assert any("duplicate source response in this import" in warning for warning in preview.warnings)
    first = service.import_records(owner, "fictional-form", source[:1], apply=True, request_id=uuid4())
    second = service.import_records(owner, "fictional-form", source[:1], apply=True, request_id=uuid4())
    assert first.written == 1 and second.written == 0
    assert len(repo.list_rows("IntakeRequests")) == 1


def test_intake_review_enforces_state_transitions() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    service = IntakeService(repo)
    service.import_records(owner, "fictional-form", [{"sourceResponseId": "transition", "requestType": "NEW_CLIENT"}], apply=True, request_id=uuid4())
    intake_id = UUID(repo.list_rows("IntakeRequests")[0]["IntakeRequestID"])
    try:
        service.review(owner, intake_id, "PROMOTE", {}, expected_version=1, request_id=uuid4())
    except ValueError as error:
        assert "IN_REVIEW" in str(error)
    else:
        raise AssertionError("promotion from NEW must be rejected")
    reviewed = service.review(owner, intake_id, "REVIEW", {}, expected_version=1, request_id=uuid4())
    assert reviewed.status is IntakeStatus.IN_REVIEW
    rejected = service.review(owner, intake_id, "REJECT", {}, expected_version=2, request_id=uuid4())
    assert rejected.status is IntakeStatus.REJECTED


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


def test_intake_review_retry_is_repository_validated() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    service = IntakeService(repo)
    service.import_records(owner, "fictional-form", [{"sourceResponseId": "retry", "requestType": "NEW_CLIENT"}], apply=True, request_id=uuid4())
    intake_id = UUID(repo.list_rows("IntakeRequests")[0]["IntakeRequestID"])
    request_id = uuid4()
    first = service.review(owner, intake_id, "REVIEW", {}, expected_version=1, request_id=request_id)
    replay = service.review(owner, intake_id, "REVIEW", {}, expected_version=1, request_id=request_id)
    assert first.version == replay.version and replay.replayed is True
    with pytest.raises(IdempotencyConflict):
        service.review(owner, intake_id, "REJECT", {}, expected_version=1, request_id=request_id)


def test_intake_promotion_retry_detects_changed_mapping() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    service = IntakeService(repo)
    service.import_records(owner, "fictional-form", [{"sourceResponseId": "promotion-retry", "requestType": "NEW_CLIENT"}], apply=True, request_id=uuid4())
    intake_id = UUID(repo.list_rows("IntakeRequests")[0]["IntakeRequestID"])
    service.review(owner, intake_id, "REVIEW", {}, expected_version=1, request_id=uuid4())
    request_id = uuid4()
    fields = {"displayName": "Fictional Promoted Family", "recordState": "ACTIVE",
              "contacts": [{"contact_type": "PHONE", "contact_value": "9876543210", "is_primary": True, "whatsapp_enabled": True}]}
    first = service.review(owner, intake_id, "PROMOTE", fields, expected_version=2, request_id=request_id)
    replay = service.review(owner, intake_id, "PROMOTE", fields, expected_version=2, request_id=request_id)
    assert first.replayed is False and replay.replayed is True
    with pytest.raises(IdempotencyConflict):
        service.review(owner, intake_id, "PROMOTE", {**fields, "displayName": "Changed Fictional Family"}, expected_version=2, request_id=request_id)


def test_update_request_promotion_creates_explicit_client_follow_up_task() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client = ClientCreationService(repo).create(
        ClientCreateInput.model_validate({
            "display_name": "Fictional Correction Family", "record_state": "ACTIVE",
            "contacts": [{"contact_type": "PHONE", "contact_value": "9876543213", "is_primary": True}],
        }), request_id=uuid4(), user_id=owner.user_id, user_email=owner.email,
    )
    service = IntakeService(repo)
    service.import_records(owner, "fictional-form", [{"sourceResponseId": "correction", "requestType": "UPDATE_REQUEST"}], apply=True, request_id=uuid4())
    intake_id = UUID(repo.list_rows("IntakeRequests")[0]["IntakeRequestID"])
    service.review(owner, intake_id, "REVIEW", {}, expected_version=1, request_id=uuid4())
    result = service.review(owner, intake_id, "PROMOTE", {
        "clientId": str(client.client_id), "title": "Confirm corrected ceremony details",
        "note": "Fictional correction request requires admin follow-up.", "isBlocking": True,
    }, expected_version=2, request_id=uuid4())
    assert result.status is IntakeStatus.PROMOTED
    assert result.promoted_entity_refs[0]["entityType"] == "TASK"
    task = repo.list_rows("Tasks")[0]
    assert task["RelatedEntityType"] == "CLIENT"
    assert task["RelatedEntityID"] == str(client.client_id)
    assert task["IsBlocking"] is True


def test_update_request_promotion_requires_explicit_client_and_title() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    service = IntakeService(repo)
    service.import_records(owner, "fictional-form", [{"sourceResponseId": "invalid-correction", "requestType": "UPDATE_REQUEST"}], apply=True, request_id=uuid4())
    intake_id = UUID(repo.list_rows("IntakeRequests")[0]["IntakeRequestID"])
    service.review(owner, intake_id, "REVIEW", {}, expected_version=1, request_id=uuid4())
    with pytest.raises(ValueError, match="existing clientId"):
        service.review(owner, intake_id, "PROMOTE", {"title": "Missing client mapping"}, expected_version=2, request_id=uuid4())
    assert repo.list_rows("Tasks") == []
