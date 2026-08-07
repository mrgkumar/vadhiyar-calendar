from uuid import uuid4

from app.auth.models import ApplicationUser
from app.models.enums import Role
from app.repositories.transactional import MutationRequest, TransactionalInMemorySheetsRepository
from app.services.sync import AuthorizedSyncService


def user(role: Role, colleague_id=None) -> ApplicationUser:
    return ApplicationUser(user_id=uuid4(), google_subject=f"{role.value}-fixture", email="fixture@example.test",
                           display_name="Fictional User", role=role, colleague_id=colleague_id)


def test_assistant_bootstrap_is_assignment_scoped_and_removes_internal_notes() -> None:
    repo = TransactionalInMemorySheetsRepository()
    colleague = uuid4(); client = uuid4(); event = uuid4()
    # These payloads are synthetic and intentionally contain no real people.
    repo.apply(MutationRequest(request_id=uuid4(), action="seed.client", entity_type="Clients", entity_id=client, operation="CREATE", record={
        "ClientID": str(client), "DisplayName": "Fictional Family", "FamilyName": None, "PreferredLanguage": None,
        "PreferredContactMethod": None, "AddressLine": None, "Locality": None, "City": None, "PostalCode": None,
        "MapsURL": None, "GeneralNotes": "private", "RecordState": "ACTIVE", "Version": 1, "CreatedAt": "", "CreatedBy": "fixture",
        "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None}))
    event_row = {"EventID": str(event), "EventSeriesID": None, "OccurrenceKey": None, "OccurrenceSource": "MANUAL", "OccurrenceOverride": False,
                 "GeneratedFromSeriesVersion": None, "ClientID": str(client), "EventTypeID": None, "Title": "Fictional ceremony",
                 "StartDateTimeUTC": "2026-08-08T10:00:00+00:00", "EndDateTimeUTC": "2026-08-08T11:00:00+00:00", "Timezone": "Asia/Kolkata",
                 "Location": "Fictional locality", "LocationPending": False, "MapsURL": None, "LifecycleStatus": "CONFIRMED",
                 "ClientConfirmationStatus": "CONFIRMED", "AssistantCoverageStatus": "CONFIRMED", "ReadinessStatus": "READY",
                 "ReadinessReasonJSON": "[]", "LastOperationalCalculatedAt": None, "Requirements": None, "AssistantVisibleNotes": "Be on time",
                 "InternalNotes": "admin only", "CalendarProjectionRequired": False, "CalendarEventID": None, "CalendarSyncStatus": "NOT_REQUIRED",
                 "Version": 1, "CreatedAt": "", "CreatedBy": "fixture", "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None}
    repo.apply(MutationRequest(request_id=uuid4(), action="seed.event", entity_type="Events", entity_id=event, operation="CREATE", record=event_row))
    assignment = {"AssignmentID": str(uuid4()), "EventID": str(event), "ColleagueID": str(colleague), "AssignedRole": "Assistant", "AssignmentStatus": "CONFIRMED",
                  "AssistantNote": None, "AssignedAt": "", "RespondedAt": "", "Version": 1, "CreatedAt": "", "CreatedBy": "fixture", "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None}
    repo.apply(MutationRequest(request_id=uuid4(), action="seed.assignment", entity_type="EventAssignments", entity_id=uuid4(), operation="CREATE", record=assignment))

    payload = AuthorizedSyncService(repo).bootstrap(user(Role.ASSISTANT, colleague))
    assert len(payload.records["Events"]) == 1
    assert "InternalNotes" not in payload.records["Events"][0]
    assert payload.records["Clients"][0]["DisplayName"] == "Fictional Family"


def test_admin_bootstrap_includes_authorized_rows() -> None:
    repo = TransactionalInMemorySheetsRepository()
    payload = AuthorizedSyncService(repo).bootstrap(user(Role.ADMIN))
    assert payload.environment == "development"
    assert payload.cursor == 0


def test_intake_bootstrap_is_admin_only_and_remains_quarantined() -> None:
    repo = TransactionalInMemorySheetsRepository()
    intake_id = uuid4()
    repo.apply(MutationRequest(request_id=uuid4(), action="seed.intake", entity_type="IntakeRequests", entity_id=intake_id, operation="CREATE", record={
        "IntakeRequestID": str(intake_id), "SourceID": "fictional-form", "SourceResponseID": "1", "RequestType": "NEW_CLIENT",
        "SubmitterName": "Fictional Submitter", "SubmitterContact": None, "ClientName": "Fictional Intake Family", "EventTypeText": None,
        "RequestedDate": None, "RequestedTime": None, "Location": None, "PreferredLanguage": None, "Notes": "Fictional request",
        "RawPayloadJSON": {}, "IntakeStatus": "NEW", "ReviewedBy": None, "ReviewedAt": None, "PromotedEntityRefsJSON": [],
        "Version": 1, "CreatedAt": "", "CreatedBy": "fixture", "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None,
    }))
    admin_payload = AuthorizedSyncService(repo).bootstrap(user(Role.ADMIN))
    assistant_payload = AuthorizedSyncService(repo).bootstrap(user(Role.ASSISTANT, uuid4()))
    assert admin_payload.records["IntakeRequests"][0]["IntakeRequestID"] == str(intake_id)
    assert assistant_payload.records["IntakeRequests"] == []
    assert admin_payload.records["Clients"] == []
