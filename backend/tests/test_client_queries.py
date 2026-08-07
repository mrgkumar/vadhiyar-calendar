from uuid import uuid4

from app.auth.models import ApplicationUser
from app.models.enums import Role
from app.services.clients import ClientReadService


def make_user(role: Role, colleague_id=None) -> ApplicationUser:
    return ApplicationUser(user_id=uuid4(), google_subject="fixture", email="fixture@example.test",
                           display_name="Fictional User", role=role, colleague_id=colleague_id)


def rows():
    colleague, assigned_event, assigned_client, other_client = uuid4(), uuid4(), uuid4(), uuid4()
    clients = [
        {"ClientID": str(assigned_client), "DisplayName": "Assigned Fictional Family", "City": "Fictional City", "DeletedAt": ""},
        {"ClientID": str(other_client), "DisplayName": "Other Fictional Family", "City": "Other City", "DeletedAt": ""},
    ]
    contacts = [{"ClientContactID": str(uuid4()), "ClientID": str(assigned_client), "ContactValue": "+9876543210", "DeletedAt": ""}]
    events = [{"EventID": str(assigned_event), "ClientID": str(assigned_client), "DeletedAt": ""}]
    assignments = [{"AssignmentID": str(uuid4()), "EventID": str(assigned_event), "ColleagueID": str(colleague), "DeletedAt": ""}]
    return colleague, assigned_client, other_client, {"Clients": clients, "ClientContacts": contacts,
                                                       "ClientImportantDates": [], "Events": events, "EventAssignments": assignments}


class Repo:
    def __init__(self, values): self.values = values
    def list_rows(self, sheet_name): return self.values[sheet_name]


def test_assistant_sees_only_clients_related_to_own_assignments() -> None:
    colleague, assigned, other, values = rows()
    service = ClientReadService(Repo(values))
    result = service.list(make_user(Role.ASSISTANT, colleague))
    assert [item["ClientID"] for item in result] == [str(assigned)]
    assert service.get(make_user(Role.ASSISTANT, colleague), uuid4()) is None


def test_admin_can_read_detail_with_contacts_and_important_dates() -> None:
    _, assigned, _, values = rows()
    detail = ClientReadService(Repo(values)).get(make_user(Role.ADMIN), assigned)
    assert detail is not None
    assert detail.client["DisplayName"] == "Assigned Fictional Family"
    assert detail.contacts[0]["ContactValue"] == "+9876543210"
