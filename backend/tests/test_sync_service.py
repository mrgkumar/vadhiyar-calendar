import json
from collections import Counter
from uuid import uuid4

from app.auth.models import ApplicationUser
from app.models.enums import Role, SyncOperation
from app.repositories.transactional import MutationRequest, TransactionalInMemorySheetsRepository
from app.services.sync import AuthorizedSyncService


class CountingSyncRepository:
    def __init__(self, delegate: TransactionalInMemorySheetsRepository) -> None:
        self.delegate = delegate
        self.calls: Counter[str] = Counter()

    def list_rows(self, sheet_name: str) -> list[dict[str, object]]:
        self.calls[sheet_name] += 1
        return self.delegate.list_rows(sheet_name)

    def list_changes(self, after_sequence: int = 0) -> list[dict[str, object]]:
        self.calls["SyncChanges"] += 1
        return self.delegate.list_changes(after_sequence)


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
        "MapsURL": None, "GeneralNotes": "private", "PanchangamRitualProfileJSON": "{}", "RecordState": "ACTIVE", "Version": 1, "CreatedAt": "", "CreatedBy": "fixture",
        "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None}))
    repo.append_rows("ClientContacts", [{
        "ClientContactID": str(uuid4()), "ClientID": str(client), "ContactType": "PHONE", "Label": "Primary",
        "ContactValue": "+91 90000 00001", "NormalizedValue": "+9190000000001", "IsPrimary": True,
        "WhatsAppEnabled": True, "RecordState": "ACTIVE", "Version": 1, "CreatedAt": "", "CreatedBy": "fixture",
        "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None,
    }])
    event_row = {"EventID": str(event), "EventSeriesID": None, "OccurrenceKey": None, "OccurrenceSource": "MANUAL", "OccurrenceOverride": False,
                 "GeneratedFromSeriesVersion": None, "ClientID": str(client), "EventTypeID": None, "Title": "Fictional ceremony",
                 "StartDateTimeUTC": "2026-08-08T10:00:00+00:00", "EndDateTimeUTC": "2026-08-08T11:00:00+00:00", "Timezone": "Asia/Kolkata",
                 "Location": "Fictional locality", "LocationPending": False, "MapsURL": None, "LifecycleStatus": "CONFIRMED",
                     "ClientConfirmationStatus": "CONFIRMED", "AssistantCoverageStatus": "CONFIRMED", "CoverageRequired": True, "ReadinessStatus": "READY",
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
    assert payload.records["ClientContacts"][0]["WhatsAppEnabled"] is True


def test_assistant_contact_delta_is_scoped_to_assigned_client() -> None:
    repo = TransactionalInMemorySheetsRepository()
    colleague = uuid4(); client = uuid4(); event = uuid4(); contact = uuid4()
    client_row = {column: None for column in repo.schema.worksheets["Clients"]}
    client_row.update({"ClientID": str(client), "DisplayName": "Fictional Family", "RecordState": "ACTIVE", "Version": 1})
    repo.append_rows("Clients", [client_row])
    event_row = {column: None for column in repo.schema.worksheets["Events"]}
    event_row.update({"EventID": str(event), "ClientID": str(client), "Version": 1})
    repo.append_rows("Events", [event_row])
    assignment_row = {column: None for column in repo.schema.worksheets["EventAssignments"]}
    assignment_row.update({"AssignmentID": str(uuid4()), "EventID": str(event), "ColleagueID": str(colleague), "Version": 1})
    repo.append_rows("EventAssignments", [assignment_row])
    contact_row = {column: None for column in repo.schema.worksheets["ClientContacts"]}
    contact_row.update({"ClientContactID": str(contact), "ClientID": str(client), "ContactType": "EMAIL",
                        "ContactValue": "fictional@example.test", "NormalizedValue": "fictional@example.test",
                        "IsPrimary": False, "WhatsAppEnabled": False, "RecordState": "ACTIVE", "Version": 1})
    repo.apply(MutationRequest(request_id=uuid4(), action="seed.contact", entity_type="ClientContacts", entity_id=contact,
                               operation="CREATE", record=contact_row))
    changes = AuthorizedSyncService(repo).delta(user(Role.ASSISTANT, colleague), 0).changes
    assert any(change.entity_type == "ClientContacts" and change.operation is SyncOperation.UPSERT for change in changes)


def test_admin_bootstrap_includes_authorized_rows() -> None:
    repo = TransactionalInMemorySheetsRepository()
    payload = AuthorizedSyncService(repo).bootstrap(user(Role.ADMIN))
    assert payload.environment == "development"
    assert payload.cursor == 0


def test_curated_panchangam_rows_are_admin_only_in_bootstrap() -> None:
    repo = TransactionalInMemorySheetsRepository()
    panchangam_id = uuid4()
    repo.append_rows("PanchangamDates", [{
        "PanchangamDateID": str(panchangam_id), "GregorianDate": "2026-08-15", "Timezone": "Asia/Kolkata",
            "PanchangamProfileID": "fictional-thanjavur-vakya", "CalendarTradition": "VAKYA",
            "Vara": "SATURDAY",
            "Masa": "SHRAVANA", "Paksha": "KRISHNA", "Tithi": "ASHTAMI", "Nakshatra": "ROHINI",
            "TithiStartLocal": "2026-08-14T20:00:00+05:30", "TithiEndLocal": "2026-08-15T20:00:00+05:30",
            "NakshatraStartLocal": "2026-08-15T01:00:00+05:30", "NakshatraEndLocal": "2026-08-15T13:00:00+05:30",
            "Yoga": "FICTIONAL_YOGA", "Karana": "FICTIONAL_KARANA",
            "IsAmavasya": False, "SourceLabel": "Fictional curated source", "SourceVersion": "2026-v1",
            "SourceRevision": "fictional-revision", "SunriseLocal": "06:02", "SunsetLocal": "18:48",
            "PanchangamDayStartLocal": "2026-08-15T06:02:00+05:30", "PanchangamDayEndLocal": "2026-08-16T06:02:00+05:30",
            "SourceWarningJSON": "[]", "BoundaryAuditJSON": "{}",
                "RahuKalamJSON": "{}", "YamagandamJSON": "{}", "GulikaKalamJSON": "{}", "DurmuhurthamJSON": "{}", "VarjyamJSON": "{}", "AbhijitJSON": "{}",
        "Verified": True, "ImportedAt": "2026-08-08T00:00:00+00:00", "RecordState": "ACTIVE", "Version": 1,
        "CreatedAt": "", "CreatedBy": "fixture", "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None,
    }])
    admin = AuthorizedSyncService(repo).bootstrap(user(Role.ADMIN))
    assistant = AuthorizedSyncService(repo).bootstrap(user(Role.ASSISTANT, uuid4()))
    assert admin.records["PanchangamDates"][0]["PanchangamDateID"] == str(panchangam_id)
    assert assistant.records["PanchangamDates"] == []


def test_dataset_generation_comes_from_system_state() -> None:
    repo = TransactionalInMemorySheetsRepository()
    repo.append_rows("SystemState", [{"Key": "DATASET_GENERATION", "Value": "generation-42", "UpdatedAt": "fixture"}])
    service = AuthorizedSyncService(repo)
    assert service.bootstrap(user(Role.ADMIN)).dataset_generation == "generation-42"
    assert service.delta(user(Role.ADMIN), 0).dataset_generation == "generation-42"


def test_users_are_admin_only_in_bootstrap() -> None:
    repo = TransactionalInMemorySheetsRepository()
    user_id = uuid4()
    repo.append_rows("Users", [{
        "UserID": str(user_id), "GoogleSubject": "fictional-subject", "Email": "fictional@example.test",
        "DisplayName": "Fictional Admin", "Role": "ADMIN", "ColleagueID": None, "Active": True,
        "AuthorizationVersion": 2, "LastLoginAt": None, "Version": 2, "CreatedAt": "", "CreatedBy": "fixture",
        "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None,
    }])
    admin = AuthorizedSyncService(repo).bootstrap(user(Role.ADMIN))
    assistant = AuthorizedSyncService(repo).bootstrap(user(Role.ASSISTANT, uuid4()))
    assert admin.records["Users"][0]["UserID"] == str(user_id)
    assert assistant.records["Users"] == []


def test_calendar_queue_is_admin_only_in_bootstrap() -> None:
    repo = TransactionalInMemorySheetsRepository()
    queue_id = uuid4()
    repo.apply(MutationRequest(request_id=uuid4(), action="seed.calendar", entity_type="CalendarSyncQueue", entity_id=queue_id, operation="CREATE", record={
        "QueueID": str(queue_id), "EventID": str(uuid4()), "Operation": "CREATE", "Status": "FAILED", "AttemptCount": 1,
        "NextAttemptAt": None, "LastAttemptAt": None, "LastErrorCode": "CALENDAR_NOT_CONFIGURED", "LastErrorMessage": "Fictional setup missing.",
        "Version": 1, "CreatedAt": "", "CreatedBy": "fixture", "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None,
    }))
    admin = AuthorizedSyncService(repo).bootstrap(user(Role.ADMIN))
    assistant = AuthorizedSyncService(repo).bootstrap(user(Role.ASSISTANT, uuid4()))
    assert admin.records["CalendarSyncQueue"][0]["QueueID"] == str(queue_id)
    assert assistant.records["CalendarSyncQueue"] == []


def test_assistant_delta_does_not_receive_tombstones_for_admin_only_entities() -> None:
    repo = TransactionalInMemorySheetsRepository()
    assistant = user(Role.ASSISTANT, uuid4())
    id_columns = {"CalendarSyncQueue": "QueueID", "EventSeries": "EventSeriesID", "PanchangamDates": "PanchangamDateID",
                  "IntakeRequests": "IntakeRequestID", "Users": "UserID", "EventTypes": "EventTypeID"}
    for entity_type, id_column in id_columns.items():
        entity_id = uuid4()
        record = {column: "" for column in repo.schema.worksheets[entity_type]}
        record.update({id_column: str(entity_id), "Version": 1, "DeletedAt": None})
        repo.apply(MutationRequest(request_id=uuid4(), action="seed.hidden-create", entity_type=entity_type,
                                   entity_id=entity_id, operation="CREATE", record=record))
        repo.apply(MutationRequest(request_id=uuid4(), action="seed.hidden-delete", entity_type=entity_type,
                                   entity_id=entity_id, operation="DELETE", record={}, expected_version=1))
    assert AuthorizedSyncService(repo).delta(assistant, 0).changes == []


def test_assistant_delta_does_not_revoke_unrelated_assignment_or_colleague_ids() -> None:
    repo = TransactionalInMemorySheetsRepository()
    assistant_colleague = uuid4()
    other_colleague = uuid4()
    assignment_id = uuid4()
    assignment = {column: "" for column in repo.schema.worksheets["EventAssignments"]}
    assignment.update({"AssignmentID": str(assignment_id), "EventID": str(uuid4()), "ColleagueID": str(other_colleague),
                       "Version": 1, "DeletedAt": None})
    repo.apply(MutationRequest(request_id=uuid4(), action="seed.other-assignment", entity_type="EventAssignments",
                               entity_id=assignment_id, operation="CREATE", record=assignment))
    colleague_id = uuid4()
    colleague = {column: "" for column in repo.schema.worksheets["Colleagues"]}
    colleague.update({"ColleagueID": str(colleague_id), "DisplayName": "Other Fictional Purohit", "Version": 1, "DeletedAt": None})
    repo.apply(MutationRequest(request_id=uuid4(), action="seed.other-colleague", entity_type="Colleagues",
                               entity_id=colleague_id, operation="CREATE", record=colleague))
    changes = AuthorizedSyncService(repo).delta(user(Role.ASSISTANT, assistant_colleague), 0).changes
    assert changes == []


def test_event_series_health_is_admin_only_in_bootstrap() -> None:
    repo = TransactionalInMemorySheetsRepository()
    series_id = uuid4()
    repo.apply(MutationRequest(request_id=uuid4(), action="seed.series", entity_type="EventSeries", entity_id=series_id, operation="CREATE", record={
        "EventSeriesID": str(series_id), "ClientID": str(uuid4()), "EventTypeID": None, "Title": "Fictional series", "RecurrenceMode": "PANCHANGAM_AMAVASYA",
        "RecurrenceConfigJSON": {}, "StartDate": "2026-01-01", "EndDate": None, "GenerationHorizonDate": None, "DefaultStartTime": "10:00:00",
            "DefaultDurationMinutes": 60, "DefaultLocation": None, "DefaultMapsURL": None, "DefaultRequirements": None, "DefaultCoverageRequired": True, "SeriesHealthStatus": "WARNING",
        "SeriesHealthReasonJSON": [{"code": "SOURCE_COVERAGE", "explanation": "Fictional source coverage is short."}], "LastGeneratedAt": None,
        "LastCalculatedAt": "2026-08-08T00:00:00+00:00", "RecordState": "ACTIVE", "Version": 2, "CreatedAt": "", "CreatedBy": "fixture",
        "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None,
    }))
    admin = AuthorizedSyncService(repo).bootstrap(user(Role.ADMIN))
    assistant = AuthorizedSyncService(repo).bootstrap(user(Role.ASSISTANT, uuid4()))
    assert admin.records["EventSeries"][0]["SeriesHealthStatus"] == "WARNING"
    assert assistant.records["EventSeries"] == []


def test_colleagues_and_contacts_are_projected_with_assistant_note_minimization() -> None:
    repo = TransactionalInMemorySheetsRepository()
    colleague_id = uuid4(); contact_id = uuid4()
    colleague = {"ColleagueID": str(colleague_id), "DisplayName": "Fictional Ramesh", "RoleDescription": "Assistant purohit", "Seniority": None, "Area": "Whitefield", "Notes": "Admin-only note", "RecordState": "ACTIVE", "Version": 1, "CreatedAt": "", "CreatedBy": "fixture", "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None}
    contact = {"ColleagueContactID": str(contact_id), "ColleagueID": str(colleague_id), "ContactType": "PHONE", "Label": "Primary", "ContactValue": "+91 90000 00003", "NormalizedValue": "+919000000003", "IsPrimary": True, "WhatsAppEnabled": True, "RecordState": "ACTIVE", "Version": 1, "CreatedAt": "", "CreatedBy": "fixture", "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None}
    repo.append_rows("Colleagues", [colleague]); repo.append_rows("ColleagueContacts", [contact])
    admin = AuthorizedSyncService(repo).bootstrap(user(Role.ADMIN))
    assistant = AuthorizedSyncService(repo).bootstrap(user(Role.ASSISTANT, colleague_id))
    assert admin.records["Colleagues"][0]["Notes"] == "Admin-only note"
    assert assistant.records["Colleagues"][0]["DisplayName"] == "Fictional Ramesh"
    assert "Notes" not in assistant.records["Colleagues"][0]
    assert assistant.records["ColleagueContacts"][0]["ColleagueID"] == str(colleague_id)


def test_event_types_are_projected_only_to_admin_catalogs() -> None:
    repo = TransactionalInMemorySheetsRepository()
    event_type_id = uuid4()
    repo.append_rows("EventTypes", [{
        "EventTypeID": str(event_type_id), "Name": "Fictional Homam", "DefaultDurationMinutes": 60,
        "DefaultPreparationNote": None, "DefaultRequirements": "Fictional requirements", "RecordState": "ACTIVE",
        "SortOrder": 1, "Version": 2, "CreatedAt": "", "CreatedBy": "fixture", "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None,
    }])
    admin = AuthorizedSyncService(repo).bootstrap(user(Role.ADMIN))
    assistant = AuthorizedSyncService(repo).bootstrap(user(Role.ASSISTANT, uuid4()))
    assert admin.records["EventTypes"][0]["EventTypeID"] == str(event_type_id)
    assert assistant.records["EventTypes"] == []


def test_client_important_dates_follow_authorized_client_projection() -> None:
    repo = TransactionalInMemorySheetsRepository()
    client_id = uuid4(); event_id = uuid4(); date_id = uuid4(); colleague_id = uuid4()
    repo.append_rows("Events", [{"EventID": str(event_id), "EventSeriesID": None, "OccurrenceKey": None, "OccurrenceSource": "MANUAL", "OccurrenceOverride": False, "GeneratedFromSeriesVersion": None, "ClientID": str(client_id), "EventTypeID": None, "Title": "Fictional ceremony", "StartDateTimeUTC": "2026-08-08T10:00:00+00:00", "EndDateTimeUTC": "2026-08-08T11:00:00+00:00", "Timezone": "Asia/Kolkata", "Location": None, "LocationPending": True, "MapsURL": None, "LifecycleStatus": "CONFIRMED", "ClientConfirmationStatus": "CONFIRMED", "AssistantCoverageStatus": "CONFIRMED", "CoverageRequired": True, "ReadinessStatus": "READY", "ReadinessReasonJSON": [], "LastOperationalCalculatedAt": None, "Requirements": None, "AssistantVisibleNotes": None, "InternalNotes": None, "CalendarProjectionRequired": False, "CalendarEventID": None, "CalendarSyncStatus": "NOT_REQUIRED", "Version": 1, "CreatedAt": "", "CreatedBy": "fixture", "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None}])
    assignment_id = uuid4()
    repo.apply(MutationRequest(request_id=uuid4(), action="seed.delta.assignment", entity_type="EventAssignments", entity_id=assignment_id, operation="CREATE", record={"AssignmentID": str(assignment_id), "EventID": str(event_id), "ColleagueID": str(colleague_id), "AssignedRole": "Assistant", "AssignmentStatus": "CONFIRMED", "AssistantNote": None, "AssignedAt": "", "RespondedAt": "", "Version": 1, "CreatedAt": "", "CreatedBy": "fixture", "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None}))
    repo.append_rows("ClientImportantDates", [{"ClientImportantDateID": str(date_id), "ClientID": str(client_id), "Label": "Fictional anniversary", "DateMode": "GREGORIAN_ANNUAL", "GregorianMonth": 8, "GregorianDay": 15, "LinkedEventSeriesID": None, "Notes": "Fictional note", "RecordState": "ACTIVE", "Version": 2, "CreatedAt": "", "CreatedBy": "fixture", "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None}])
    admin = AuthorizedSyncService(repo).bootstrap(user(Role.ADMIN))
    assistant = AuthorizedSyncService(repo).bootstrap(user(Role.ASSISTANT, colleague_id))
    assert admin.records["ClientImportantDates"][0]["ClientImportantDateID"] == str(date_id)
    assert assistant.records["ClientImportantDates"][0]["ClientID"] == str(client_id)


def test_assistant_event_delta_uses_assigned_colleague_not_event_id() -> None:
    repo = TransactionalInMemorySheetsRepository()
    event_id = uuid4(); colleague_id = uuid4(); other_colleague_id = uuid4()
    repo.append_rows("EventAssignments", [{"AssignmentID": str(uuid4()), "EventID": str(event_id), "ColleagueID": str(colleague_id), "AssignedRole": "Assistant", "AssignmentStatus": "CONFIRMED", "AssistantNote": None, "AssignedAt": "", "RespondedAt": "", "Version": 1, "CreatedAt": "", "CreatedBy": "fixture", "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None}])
    event = {"EventID": str(event_id), "EventSeriesID": None, "OccurrenceKey": None, "OccurrenceSource": "MANUAL", "OccurrenceOverride": False, "GeneratedFromSeriesVersion": None, "ClientID": str(uuid4()), "EventTypeID": None, "Title": "Fictional delta event", "StartDateTimeUTC": "2026-08-08T10:00:00+00:00", "EndDateTimeUTC": "2026-08-08T11:00:00+00:00", "Timezone": "Asia/Kolkata", "Location": None, "LocationPending": True, "MapsURL": None, "LifecycleStatus": "CONFIRMED", "ClientConfirmationStatus": "CONFIRMED", "AssistantCoverageStatus": "CONFIRMED", "CoverageRequired": True, "ReadinessStatus": "READY", "ReadinessReasonJSON": [], "LastOperationalCalculatedAt": None, "Requirements": None, "AssistantVisibleNotes": "Fictional visible note", "InternalNotes": "Admin only", "CalendarProjectionRequired": False, "CalendarEventID": None, "CalendarSyncStatus": "NOT_REQUIRED", "Version": 2, "CreatedAt": "", "CreatedBy": "fixture", "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None}
    repo.apply(MutationRequest(request_id=uuid4(), action="seed.delta.event", entity_type="Events", entity_id=event_id, operation="CREATE", record=event))
    payload = AuthorizedSyncService(repo).delta(user(Role.ASSISTANT, colleague_id), 0)
    assert any(change.entity_type == "Events" and change.operation is SyncOperation.UPSERT for change in payload.changes)
    event_change = next(change for change in payload.changes if change.entity_type == "Events")
    assert event_change.payload is not None
    assert "InternalNotes" not in event_change.payload
    assert AuthorizedSyncService(repo).delta(user(Role.ASSISTANT, other_colleague_id), 0).changes[-1].operation is SyncOperation.REVOKE


def test_assignment_access_withdrawal_revokes_dependent_cached_projections() -> None:
    repo = TransactionalInMemorySheetsRepository()
    colleague_id = uuid4(); client_id = uuid4(); event_id = uuid4(); assignment_id = uuid4()
    contact_id = uuid4(); date_id = uuid4(); task_id = uuid4(); conflict_id = uuid4()
    def full(sheet: str, values: dict[str, object]) -> dict[str, object]:
        row = {column: None for column in repo.schema.worksheets[sheet]}
        row.update(values)
        return row
    repo.append_rows("Clients", [full("Clients", {"ClientID": str(client_id), "DisplayName": "Fictional Family", "RecordState": "ACTIVE", "Version": 1})])
    repo.append_rows("Events", [full("Events", {"EventID": str(event_id), "ClientID": str(client_id), "Version": 1})])
    repo.append_rows("ClientContacts", [full("ClientContacts", {"ClientContactID": str(contact_id), "ClientID": str(client_id), "ContactType": "PHONE", "ContactValue": "+91 90000 00001", "NormalizedValue": "+9190000000001", "IsPrimary": True, "WhatsAppEnabled": True, "RecordState": "ACTIVE", "Version": 1})])
    repo.append_rows("ClientImportantDates", [full("ClientImportantDates", {"ClientImportantDateID": str(date_id), "ClientID": str(client_id), "Label": "Fictional date", "DateMode": "GREGORIAN_ANNUAL", "GregorianMonth": 8, "GregorianDay": 15, "RecordState": "ACTIVE", "Version": 1})])
    repo.append_rows("Tasks", [full("Tasks", {"TaskID": str(task_id), "RelatedEntityType": "EVENT", "RelatedEntityID": str(event_id), "Title": "Fictional task", "TaskStatus": "OPEN", "Version": 1})])
    repo.append_rows("DetectedConflicts", [full("DetectedConflicts", {"ConflictID": str(conflict_id), "EventID": str(event_id), "ConflictType": "TIME_BUFFER", "Severity": "WARNING", "ReasonCode": "TIME_BUFFER", "ReasonText": "Fictional risk", "SuggestedAction": "Review schedule", "ConflictStatus": "OPEN", "Version": 1})])
    repo.apply(MutationRequest(request_id=uuid4(), action="seed.assignment", entity_type="EventAssignments", entity_id=assignment_id, operation="CREATE", record=full("EventAssignments", {"AssignmentID": str(assignment_id), "EventID": str(event_id), "ColleagueID": str(colleague_id), "AssignedRole": "ASSISTANT", "AssignmentStatus": "CONFIRMED", "Version": 1})))
    changes_before = AuthorizedSyncService(repo).bootstrap(user(Role.ASSISTANT, colleague_id)).cursor
    repo.apply(MutationRequest(request_id=uuid4(), action="assignment.archive", entity_type="EventAssignments", entity_id=assignment_id, operation="DELETE", record={}, expected_version=1))
    changes = AuthorizedSyncService(repo).delta(user(Role.ASSISTANT, colleague_id), changes_before).changes
    revoked = {(change.entity_type, str(change.entity_id)) for change in changes if change.operation is SyncOperation.REVOKE}
    expected = {("Events", str(event_id)), ("Clients", str(client_id)), ("ClientContacts", str(contact_id)),
                ("ClientImportantDates", str(date_id)), ("Tasks", str(task_id)), ("DetectedConflicts", str(conflict_id))}
    assert expected.issubset(revoked), f"missing={sorted(expected - revoked)} changes={[(c.entity_type, c.operation.value) for c in changes]}"
    assignment_change = next(change for change in changes if change.entity_type == "EventAssignments")
    assert assignment_change.entity_id == assignment_id and assignment_change.operation is SyncOperation.DELETE


def test_assignment_withdrawal_preserves_client_projection_shared_by_another_event() -> None:
    repo = TransactionalInMemorySheetsRepository()
    colleague_id = uuid4(); client_id = uuid4(); event_one = uuid4(); event_two = uuid4(); assignment_one = uuid4(); assignment_two = uuid4(); contact_id = uuid4()
    def full(sheet: str, values: dict[str, object]) -> dict[str, object]:
        row = {column: None for column in repo.schema.worksheets[sheet]}; row.update(values); return row
    repo.append_rows("Clients", [full("Clients", {"ClientID": str(client_id), "DisplayName": "Fictional Family", "RecordState": "ACTIVE", "Version": 1})])
    repo.append_rows("Events", [full("Events", {"EventID": str(event_one), "ClientID": str(client_id), "Version": 1}),
                                full("Events", {"EventID": str(event_two), "ClientID": str(client_id), "Version": 1})])
    repo.append_rows("ClientContacts", [full("ClientContacts", {"ClientContactID": str(contact_id), "ClientID": str(client_id), "ContactType": "PHONE", "ContactValue": "+91 90000 00001", "NormalizedValue": "+9190000000001", "IsPrimary": True, "WhatsAppEnabled": True, "RecordState": "ACTIVE", "Version": 1})])
    for assignment_id, event_id in ((assignment_one, event_one), (assignment_two, event_two)):
        repo.apply(MutationRequest(request_id=uuid4(), action="seed.assignment", entity_type="EventAssignments", entity_id=assignment_id, operation="CREATE", record=full("EventAssignments", {"AssignmentID": str(assignment_id), "EventID": str(event_id), "ColleagueID": str(colleague_id), "AssignedRole": "ASSISTANT", "AssignmentStatus": "CONFIRMED", "Version": 1})))
    cursor = AuthorizedSyncService(repo).bootstrap(user(Role.ASSISTANT, colleague_id)).cursor
    repo.apply(MutationRequest(request_id=uuid4(), action="assignment.archive", entity_type="EventAssignments", entity_id=assignment_one, operation="DELETE", record={}, expected_version=1))
    changes = AuthorizedSyncService(repo).delta(user(Role.ASSISTANT, colleague_id), cursor).changes
    revoked = {(change.entity_type, str(change.entity_id)) for change in changes if change.operation is SyncOperation.REVOKE}
    assert ("Events", str(event_one)) in revoked
    assert ("Clients", str(client_id)) not in revoked
    assert ("ClientContacts", str(contact_id)) not in revoked


def test_event_archive_revokes_dependent_client_details_for_assigned_assistant() -> None:
    repo = TransactionalInMemorySheetsRepository()
    colleague_id = uuid4(); client_id = uuid4(); event_id = uuid4(); assignment_id = uuid4(); contact_id = uuid4()
    def full(sheet: str, values: dict[str, object]) -> dict[str, object]:
        row = {column: None for column in repo.schema.worksheets[sheet]}; row.update(values); return row
    repo.append_rows("Clients", [full("Clients", {"ClientID": str(client_id), "DisplayName": "Fictional Family", "RecordState": "ACTIVE", "Version": 1})])
    repo.append_rows("Events", [full("Events", {"EventID": str(event_id), "ClientID": str(client_id), "Version": 1})])
    repo.append_rows("ClientContacts", [full("ClientContacts", {"ClientContactID": str(contact_id), "ClientID": str(client_id), "ContactType": "PHONE", "ContactValue": "+91 90000 00001", "NormalizedValue": "+9190000000001", "IsPrimary": True, "WhatsAppEnabled": True, "RecordState": "ACTIVE", "Version": 1})])
    repo.apply(MutationRequest(request_id=uuid4(), action="seed.assignment", entity_type="EventAssignments", entity_id=assignment_id, operation="CREATE", record=full("EventAssignments", {"AssignmentID": str(assignment_id), "EventID": str(event_id), "ColleagueID": str(colleague_id), "AssignedRole": "ASSISTANT", "AssignmentStatus": "CONFIRMED", "Version": 1})))
    cursor = AuthorizedSyncService(repo).bootstrap(user(Role.ASSISTANT, colleague_id)).cursor
    repo.apply(MutationRequest(request_id=uuid4(), action="event.archive", entity_type="Events", entity_id=event_id, operation="DELETE", record={}, expected_version=1))
    changes = AuthorizedSyncService(repo).delta(user(Role.ASSISTANT, colleague_id), cursor).changes
    assert any(change.entity_type == "Events" and change.operation is SyncOperation.DELETE for change in changes)
    assert any(change.entity_type == "Clients" and change.operation is SyncOperation.REVOKE for change in changes)
    assert any(change.entity_type == "ClientContacts" and change.entity_id == contact_id and change.operation is SyncOperation.REVOKE for change in changes)


def test_assistant_delta_includes_tasks_for_assigned_events() -> None:
    repo = TransactionalInMemorySheetsRepository()
    colleague_id = uuid4(); event_id = uuid4(); assignment_id = uuid4(); task_id = uuid4()
    repo.append_rows("EventAssignments", [{
        "AssignmentID": str(assignment_id), "EventID": str(event_id), "ColleagueID": str(colleague_id),
        "AssignedRole": "Assistant", "AssignmentStatus": "CONFIRMED", "AssistantNote": None,
        "AssignedAt": "", "RespondedAt": "", "Version": 1, "CreatedAt": "", "CreatedBy": "fixture",
        "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None,
    }])
    repo.apply(MutationRequest(request_id=uuid4(), action="seed.task", entity_type="Tasks", entity_id=task_id, operation="CREATE", record={
        "TaskID": str(task_id), "RelatedEntityType": "EVENT", "RelatedEntityID": str(event_id),
        "Title": "Fictional assigned task", "DueAtUTC": None, "Timezone": "Asia/Kolkata",
        "AssignedUserID": None, "TaskStatus": "OPEN", "IsBlocking": False, "WaitingOn": None,
        "Note": None, "Version": 1, "CreatedAt": "", "CreatedBy": "fixture", "UpdatedAt": "",
        "UpdatedBy": "fixture", "DeletedAt": None,
    }))
    assistant = user(Role.ASSISTANT, colleague_id)
    changes = AuthorizedSyncService(repo).delta(assistant, 0).changes
    assert any(change.entity_type == "Tasks" and change.operation is SyncOperation.UPSERT for change in changes)


def test_assistant_bootstrap_includes_tasks_assigned_directly_to_user() -> None:
    repo = TransactionalInMemorySheetsRepository()
    assistant = ApplicationUser(user_id=uuid4(), google_subject="assistant-bootstrap-fixture",
                                email="assistant@example.test", display_name="Fictional Assistant",
                                role=Role.ASSISTANT)
    task_id = uuid4()
    repo.append_rows("Tasks", [{
        "TaskID": str(task_id), "RelatedEntityType": "NONE", "RelatedEntityID": None,
        "Title": "Fictional directly assigned task", "DueAtUTC": None, "Timezone": "Asia/Kolkata",
        "AssignedUserID": str(assistant.user_id), "TaskStatus": "OPEN", "IsBlocking": False,
        "WaitingOn": None, "Note": None, "Version": 1, "CreatedAt": "", "CreatedBy": "fixture",
        "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None,
    }])
    payload = AuthorizedSyncService(repo).bootstrap(assistant)
    assert payload.records["Tasks"] == [{
        "TaskID": str(task_id), "RelatedEntityType": "NONE", "RelatedEntityID": None,
        "Title": "Fictional directly assigned task", "DueAtUTC": None, "Timezone": "Asia/Kolkata",
        "AssignedUserID": str(assistant.user_id), "TaskStatus": "OPEN", "IsBlocking": False,
        "WaitingOn": None, "Note": None, "Version": 1,
    }]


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


def test_operational_conflicts_are_projected_for_admin_and_assigned_assistant() -> None:
    repo = TransactionalInMemorySheetsRepository()
    event_id = uuid4(); colleague_id = uuid4(); conflict_id = uuid4()
    repo.append_rows("Events", [{
        "EventID": str(event_id), "EventSeriesID": None, "OccurrenceKey": None, "OccurrenceSource": "MANUAL", "OccurrenceOverride": False,
        "GeneratedFromSeriesVersion": None, "ClientID": str(uuid4()), "EventTypeID": None, "Title": "Fictional event",
        "StartDateTimeUTC": "2026-08-08T10:00:00+00:00", "EndDateTimeUTC": "2026-08-08T11:00:00+00:00", "Timezone": "Asia/Kolkata",
        "Location": "Fictional venue", "LocationPending": False, "MapsURL": None, "LifecycleStatus": "CONFIRMED",
            "ClientConfirmationStatus": "CONFIRMED", "AssistantCoverageStatus": "CONFIRMED", "CoverageRequired": True, "ReadinessStatus": "READY",
        "ReadinessReasonJSON": [], "LastOperationalCalculatedAt": None, "Requirements": None, "AssistantVisibleNotes": None, "InternalNotes": None,
        "CalendarProjectionRequired": False, "CalendarEventID": None, "CalendarSyncStatus": "NOT_REQUIRED", "Version": 1,
        "CreatedAt": "", "CreatedBy": "fixture", "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None,
    }])
    repo.apply(MutationRequest(request_id=uuid4(), action="seed.conflict", entity_type="DetectedConflicts", entity_id=conflict_id, operation="CREATE", record={
        "ConflictID": str(conflict_id), "EventID": str(event_id), "RelatedEventID": None, "ColleagueID": str(colleague_id),
        "ConflictType": "TIME_BUFFER", "Severity": "WARNING", "ReasonCode": "TIME_BUFFER", "ReasonText": "Fictional risk.",
        "SuggestedAction": "Review the schedule.", "ConflictStatus": "OPEN", "DetectedAt": "", "LastCalculatedAt": "",
        "RuleID": str(uuid4()), "RuleVersion": 1, "ResolvedAt": None, "ResolvedBy": None, "Version": 1,
        "CreatedAt": "", "CreatedBy": "fixture", "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None,
    }))
    assignment_id = uuid4()
    repo.apply(MutationRequest(request_id=uuid4(), action="seed.assignment", entity_type="EventAssignments", entity_id=assignment_id, operation="CREATE", record={
        "AssignmentID": str(assignment_id), "EventID": str(event_id), "ColleagueID": str(colleague_id), "AssignedRole": "Assistant",
        "AssignmentStatus": "CONFIRMED", "AssistantNote": None, "AssignedAt": "", "RespondedAt": "", "Version": 1,
        "CreatedAt": "", "CreatedBy": "fixture", "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None,
    }))
    assert len(AuthorizedSyncService(repo).bootstrap(user(Role.ADMIN)).records["DetectedConflicts"]) == 1
    assistant_payload = AuthorizedSyncService(repo).bootstrap(user(Role.ASSISTANT, colleague_id))
    assert len(assistant_payload.records["DetectedConflicts"]) == 1
    assert "RuleID" not in assistant_payload.records["DetectedConflicts"][0]
    assert "CreatedBy" not in assistant_payload.records["DetectedConflicts"][0]
    assert AuthorizedSyncService(repo).bootstrap(user(Role.ASSISTANT, uuid4())).records["DetectedConflicts"] == []


def test_change_feed_is_sorted_by_sequence_not_sheet_row_order() -> None:
    repo = TransactionalInMemorySheetsRepository()

    def change(sequence: int) -> dict[str, object]:
        return {
            "ChangeSeq": sequence, "AudienceKind": "ALL", "AudienceID": None,
            "EntityType": "Clients", "EntityID": str(uuid4()), "Operation": "UPSERT",
            "RecordVersion": 1, "DetailVersion": 1, "PayloadJSON": "{}",
            "ChangedAt": "fixture", "RequestID": str(uuid4()),
        }

    repo.append_rows("SyncChanges", [change(3), change(1), change(2)])
    assert [int(row["ChangeSeq"]) for row in repo.list_changes()] == [1, 2, 3]


def test_assistant_delta_loads_assignment_graph_once_per_page() -> None:
    repo = TransactionalInMemorySheetsRepository()
    colleague_id, client_id, event_id = uuid4(), uuid4(), uuid4()
    event = {column: None for column in repo.schema.worksheets["Events"]}
    event.update({"EventID": str(event_id), "ClientID": str(client_id), "DeletedAt": None})
    assignment = {column: None for column in repo.schema.worksheets["EventAssignments"]}
    assignment.update({"AssignmentID": str(uuid4()), "EventID": str(event_id), "ColleagueID": str(colleague_id), "DeletedAt": None})
    repo.append_rows("Events", [event])
    repo.append_rows("EventAssignments", [assignment])
    client_payload = {"ClientID": str(client_id), "DisplayName": "Fictional load-test family", "RecordState": "ACTIVE"}
    changes = []
    for sequence in range(1, 41):
        changes.append({"ChangeSeq": sequence, "AudienceKind": "ALL", "AudienceID": None,
                        "EntityType": "Clients", "EntityID": str(uuid4()), "Operation": "UPSERT",
                        "RecordVersion": 1, "DetailVersion": 1, "PayloadJSON": json.dumps(client_payload),
                        "ChangedAt": "fixture", "RequestID": str(uuid4())})
    repo.append_rows("SyncChanges", changes)

    counted = CountingSyncRepository(repo)
    service = AuthorizedSyncService(counted)
    counted.calls.clear()
    result = service.delta(user(Role.ASSISTANT, colleague_id), 0)

    assert len(result.changes) == 40
    assert counted.calls["SyncChanges"] == 1
    assert counted.calls["Events"] == 1
    assert counted.calls["EventAssignments"] == 1
