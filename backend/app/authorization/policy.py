from __future__ import annotations

from typing import Any

from app.auth.models import ApplicationUser
from app.models.enums import Role


class AuthorizationError(PermissionError):
    pass


def is_admin(user: ApplicationUser) -> bool:
    return user.role is Role.ADMIN


def can_update_assignment(user: ApplicationUser, assignment: dict[str, Any]) -> bool:
    return is_admin(user) or assignment.get("colleague_id") == str(user.colleague_id)


def project_event(user: ApplicationUser, event: dict[str, Any], *, assigned_colleague_ids: set[str]) -> dict[str, Any] | None:
    if not is_admin(user) and str(user.colleague_id) not in assigned_colleague_ids:
        return None
    if is_admin(user):
        return dict(event)
    visible = {key: value for key, value in event.items() if key not in {"internal_notes", "InternalNotes"}}
    return visible


def project_client(user: ApplicationUser, client: dict[str, Any], *, authorized_client_ids: set[str]) -> dict[str, Any] | None:
    if is_admin(user):
        return dict(client)
    if str(client.get("id", client.get("ClientID"))) not in authorized_client_ids:
        return None
    allowed = {"id", "ClientID", "display_name", "DisplayName", "family_name", "FamilyName", "locality", "Locality", "city", "City", "maps_url", "MapsURL", "contacts", "ContactSummary"}
    return {key: value for key, value in client.items() if key in allowed}


def project_intake(user: ApplicationUser, intake: dict[str, Any]) -> dict[str, Any] | None:
    return dict(intake) if is_admin(user) else None


def _select_fields(row: dict[str, Any], fields: set[str]) -> dict[str, Any]:
    return {key: row[key] for key in fields if key in row}


def project_assignment(user: ApplicationUser, assignment: dict[str, Any]) -> dict[str, Any] | None:
    if is_admin(user):
        return dict(assignment)
    if str(assignment.get("ColleagueID")) != str(user.colleague_id):
        return None
    return _select_fields(assignment, {
        "AssignmentID", "EventID", "ColleagueID", "AssignedRole", "AssignmentStatus",
        "AssistantNote", "AssignedAt", "RespondedAt", "Version",
    })


def project_task(user: ApplicationUser, task: dict[str, Any], *, authorized_event_ids: set[str]) -> dict[str, Any] | None:
    if is_admin(user):
        return dict(task)
    if (str(task.get("AssignedUserID")) != str(user.user_id)
            and str(task.get("RelatedEntityID")) not in authorized_event_ids):
        return None
    return _select_fields(task, {
        "TaskID", "RelatedEntityType", "RelatedEntityID", "Title", "DueAtUTC", "Timezone",
        "AssignedUserID", "TaskStatus", "IsBlocking", "WaitingOn", "Note", "Version",
    })


def project_conflict(user: ApplicationUser, conflict: dict[str, Any], *, authorized_event_ids: set[str]) -> dict[str, Any] | None:
    if is_admin(user):
        return dict(conflict)
    if (str(conflict.get("EventID")) not in authorized_event_ids
            and str(conflict.get("RelatedEventID")) not in authorized_event_ids
            and str(conflict.get("ColleagueID")) != str(user.colleague_id)):
        return None
    return _select_fields(conflict, {
        "ConflictID", "EventID", "RelatedEventID", "ColleagueID", "ConflictType", "Severity",
        "ReasonCode", "ReasonText", "SuggestedAction", "ConflictStatus", "DetectedAt",
        "LastCalculatedAt", "Version",
    })
