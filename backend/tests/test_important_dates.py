from datetime import UTC
from uuid import uuid4

import pytest

from app.auth.models import ApplicationUser
from app.models.enums import Role
from app.repositories.transactional import TransactionalInMemorySheetsRepository
from app.services.clients import ClientCreationService
from app.services.important_dates import ImportantDateCreate, ImportantDateService
from app.tests_support import client_create_input


def test_gregorian_important_date_is_persisted_and_replayed() -> None:
    repo = TransactionalInMemorySheetsRepository()
    user = ApplicationUser(user_id=uuid4(), google_subject="admin", email="fixture@example.test", display_name="Fictional Admin", role=Role.ADMIN)
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    service = ImportantDateService(repo)
    data = ImportantDateCreate(label="Fictional anniversary", date_mode="GREGORIAN_ANNUAL", gregorian_month=2, gregorian_day=29)
    request_id = uuid4()
    first = service.create(user, client_id, data, request_id=request_id)
    replay = service.create(user, client_id, data, request_id=request_id)
    assert replay.replayed is True and replay.important_date_id == first.important_date_id
    assert len(repo.list_rows("ClientImportantDates")) == 1


def test_invalid_gregorian_date_is_rejected_without_writes() -> None:
    with pytest.raises(ValueError, match="invalid"):
        ImportantDateCreate(label="Invalid", date_mode="GREGORIAN_ANNUAL", gregorian_month=2, gregorian_day=30)


def test_assistant_cannot_mutate_important_dates() -> None:
    repo = TransactionalInMemorySheetsRepository()
    owner = ApplicationUser(user_id=uuid4(), google_subject="admin", email="admin@example.test", display_name="Fictional Admin", role=Role.ADMIN)
    assistant = ApplicationUser(user_id=uuid4(), google_subject="date-assistant", email="date-assistant@example.test", display_name="Fictional Assistant", role=Role.ASSISTANT)
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    with pytest.raises(PermissionError, match="administrators"):
        ImportantDateService(repo).create(assistant, client_id, ImportantDateCreate(
            label="Fictional date", date_mode="GREGORIAN_ANNUAL", gregorian_month=8, gregorian_day=8), request_id=uuid4())
