from uuid import uuid4

from app.auth.sheets_users import SheetsUserDirectory


class FakeUsers:
    def __init__(self, rows):
        self.rows = rows

    def list_rows(self, sheet_name: str):
        assert sheet_name == "Users"
        return self.rows


def row(**overrides):
    value = {
        "UserID": str(uuid4()), "GoogleSubject": "subject", "Email": "fictional@example.test",
        "DisplayName": "Fictional User", "Role": "ASSISTANT", "ColleagueID": "",
        "Active": "TRUE", "AuthorizationVersion": "3", "DeletedAt": "",
    }
    value.update(overrides)
    return value


def test_sheets_user_directory_maps_active_authorization_row() -> None:
    user = SheetsUserDirectory(FakeUsers([row()])).find_active_by_subject("subject")
    assert user is not None
    assert user.role.value == "ASSISTANT"
    assert user.authorization_version == 3


def test_sheets_user_directory_fail_closes_inactive_deleted_and_malformed_rows() -> None:
    directory = SheetsUserDirectory(FakeUsers([
        row(Active="FALSE"), row(DeletedAt="2026-08-08T00:00:00Z"), row(Role="NOT_A_ROLE"),
    ]))
    assert directory.find_active_by_subject("subject") is None
