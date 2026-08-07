from uuid import uuid4

from app.auth.models import ApplicationUser
from app.authorization.policy import can_update_assignment, project_client, project_event, project_intake
from app.models.enums import Role


def users() -> tuple[ApplicationUser, ApplicationUser]:
    colleague_id = uuid4()
    admin = ApplicationUser(user_id=uuid4(), google_subject="admin-sub", email="admin@example.test", display_name="Admin", role=Role.ADMIN)
    assistant = ApplicationUser(user_id=uuid4(), google_subject="assistant-sub", email="assistant@example.test", display_name="Assistant", role=Role.ASSISTANT, colleague_id=colleague_id)
    return admin, assistant


def test_assistant_projection_excludes_admin_notes_and_unassigned_records() -> None:
    _, assistant = users()
    event = {"id": "event", "internal_notes": "private", "title": "Fictional ceremony"}
    assert project_event(assistant, event, assigned_colleague_ids={str(assistant.colleague_id)}) == {"id": "event", "title": "Fictional ceremony"}
    assert project_event(assistant, event, assigned_colleague_ids={"other"}) is None


def test_assistant_can_update_only_own_assignment() -> None:
    _, assistant = users()
    assert can_update_assignment(assistant, {"colleague_id": str(assistant.colleague_id)})
    assert not can_update_assignment(assistant, {"colleague_id": str(uuid4())})


def test_assistant_client_and_intake_projection_is_minimal() -> None:
    admin, assistant = users()
    client = {"id": "client", "display_name": "Fictional Family", "internal_notes": "private", "maps_url": "https://maps.example.test"}
    assert project_client(assistant, client, authorized_client_ids={"client"}) == {"id": "client", "display_name": "Fictional Family", "maps_url": "https://maps.example.test"}
    assert project_client(assistant, client, authorized_client_ids=set()) is None
    assert project_intake(assistant, {"RawPayloadJSON": "private"}) is None
    assert project_intake(admin, {"RawPayloadJSON": "private"}) == {"RawPayloadJSON": "private"}
