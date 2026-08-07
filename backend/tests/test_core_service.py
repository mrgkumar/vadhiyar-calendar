from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.domain.entities import CeremonyState, ClientCreateInput, ContactInput
from app.models.enums import ClientConfirmationStatus, ContactType, EventLifecycleStatus, RecordState, AssignmentStatus
from app.services.core import CoreDomainService, VersionConflictError


def client() -> ClientCreateInput:
    return ClientCreateInput(record_state=RecordState.ACTIVE, family_name="Fictional Family", contacts=[ContactInput(contact_type=ContactType.PHONE, contact_value="9999999999")])


def state() -> CeremonyState:
    start = datetime(2026, 8, 7, 10, tzinfo=UTC)
    return CeremonyState(lifecycle_status=EventLifecycleStatus.TENTATIVE, client_confirmation_status=ClientConfirmationStatus.UNKNOWN, start_datetime_utc=start, end_datetime_utc=start + timedelta(hours=2), location="Fictional venue")


def test_service_requires_existing_client_and_enforces_assignment_uniqueness() -> None:
    service = CoreDomainService()
    with pytest.raises(ValueError, match="client does not exist"):
        service.create_event(uuid4(), "Ceremony", state())
    created = service.create_client(client())
    event = service.create_event(created.client_id, "Fictional Ceremony", state())
    service.assign(event.event.event_id, uuid4(), "Assistant")
    with pytest.raises(ValueError, match="already assigned"):
        assignment = event.event.state.assignments[0]
        service.assign(event.event.event_id, assignment.colleague_id, "Assistant")


def test_confirmed_event_update_is_version_checked_and_marks_follow_up() -> None:
    service = CoreDomainService()
    created = service.create_client(client())
    event_state = state()
    event_state.lifecycle_status = EventLifecycleStatus.CONFIRMED
    event_state.client_confirmation_status = ClientConfirmationStatus.CONFIRMED
    created_event = service.create_event(created.client_id, "Fictional Ceremony", event_state)
    with pytest.raises(VersionConflictError):
        service.update_event(created_event.event.event_id, expected_version=99, patch={"location": "New fictional venue"})
    updated = service.update_event(created_event.event.event_id, expected_version=1, patch={"location": "New fictional venue"})
    assert updated.material_change is not None
    assert updated.material_change.client_confirmation_status is ClientConfirmationStatus.NEEDS_FOLLOW_UP
