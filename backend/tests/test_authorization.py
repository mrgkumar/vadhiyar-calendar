from uuid import uuid4

from app.auth.models import ApplicationUser
from app.authorization.policy import (can_update_assignment, project_assignment, project_client, project_conflict,
                                      project_event, project_intake, project_task)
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


def test_assistant_nested_event_records_exclude_audit_and_rule_metadata() -> None:
    _, assistant = users()
    event_id = "event"
    assignment = {"AssignmentID": "assignment", "EventID": event_id, "ColleagueID": str(assistant.colleague_id),
                  "AssignmentStatus": "CONFIRMED", "CreatedBy": "admin", "DeletedAt": None}
    task = {"TaskID": "task", "RelatedEntityType": "EVENT", "RelatedEntityID": event_id, "Title": "Fictional task",
            "TaskStatus": "OPEN", "CreatedBy": "admin", "DeletedAt": None}
    conflict = {"ConflictID": "conflict", "EventID": event_id, "ConflictType": "TIME_BUFFER", "ReasonText": "Review",
                "SuggestedAction": "Review schedule", "RuleID": "admin-only-rule", "CreatedBy": "admin", "DeletedAt": None}
    assert "CreatedBy" not in project_assignment(assistant, assignment)
    assert "CreatedBy" not in project_task(assistant, task, authorized_event_ids={event_id})
    assert "RuleID" not in project_conflict(assistant, conflict, authorized_event_ids={event_id})
