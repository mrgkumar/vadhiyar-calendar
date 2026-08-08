from datetime import UTC, datetime
import pytest
from uuid import UUID, uuid4

from app.auth.models import ApplicationUser
from app.models.enums import OutreachChannel, Role
from app.repositories.transactional import IdempotencyConflict, TransactionalInMemorySheetsRepository
from app.services.clients import ClientCreationService
from app.services.outreach import OutreachLaunch, OutreachService
from app.tests_support import client_create_input


def admin() -> ApplicationUser:
    return ApplicationUser(user_id=uuid4(), google_subject="admin", email="admin@example.test", display_name="Fictional Admin", role=Role.ADMIN)


def test_outreach_records_launch_only_and_retries_idempotently() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    service = OutreachService(repo)
    request_id = uuid4()
    payload = OutreachLaunch(entity_type="CLIENT", entity_id=client_id, channel=OutreachChannel.WHATSAPP, context={"surface": "Today"})
    first = service.launch(owner, payload, request_id=request_id, now=datetime(2026, 8, 8, 10, tzinfo=UTC))
    second = service.launch(owner, payload, request_id=request_id, now=datetime(2026, 8, 8, 11, tzinfo=UTC))
    assert first.outreach_id == second.outreach_id and second.replayed is True
    assert len(repo.list_rows("OutreachLog")) == 1
    assert repo.list_rows("OutreachLog")[0]["Channel"] == "WHATSAPP"
    assert "delivered" not in repo.list_rows("OutreachLog")[0]["ContextJSON"]


def test_outreach_retry_with_changed_context_is_rejected() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    service = OutreachService(repo)
    request_id = uuid4()
    service.launch(owner, OutreachLaunch(entity_type="CLIENT", entity_id=client_id, channel=OutreachChannel.WHATSAPP,
                                         context={"surface": "Today"}), request_id=request_id)
    with pytest.raises(IdempotencyConflict):
        service.launch(owner, OutreachLaunch(entity_type="CLIENT", entity_id=client_id, channel=OutreachChannel.WHATSAPP,
                                             context={"surface": "Detail"}), request_id=request_id)
