from uuid import uuid4

import pytest

from app.contract_loader import contract_path
from app.models.enums import EventLifecycleStatus, Role
from app.models.records import ClientContactRow
from app.repositories.row_mapper import ROW_MODELS, RowMapper
from app.repositories.sheet_schema import InMemorySheetRepository, SheetSchema, SheetSchemaError


def test_backend_enums_are_loaded_from_contract_values() -> None:
    assert [member.value for member in Role] == ["ADMIN", "ASSISTANT"]
    assert EventLifecycleStatus.CONFIRMED.value == "CONFIRMED"


def test_shared_contract_loader_resolves_checkout_layout() -> None:
    assert contract_path("enums.json").is_file()
    assert contract_path("sheet_schema.yaml").is_file()


def test_contact_row_maps_exact_sheet_columns() -> None:
    row = ClientContactRow.model_validate({
        "ClientContactID": str(uuid4()), "ClientID": str(uuid4()), "ContactType": "PHONE",
        "Label": "Primary", "ContactValue": "+919999999999", "NormalizedValue": "+919999999999",
        "IsPrimary": "TRUE", "WhatsAppEnabled": "TRUE", "RecordState": "ACTIVE", "Version": 1,
    })
    assert row.contact_type.value == "PHONE"
    assert row.is_primary is True


def test_repository_rejects_column_drift_and_accepts_schema_rows() -> None:
    repository = InMemorySheetRepository()
    repository.append_rows("Clients", [{
        "ClientID": str(uuid4()), "DisplayName": "Fictional Family", "FamilyName": "Fictional",
        "PreferredLanguage": "English", "PreferredContactMethod": "PHONE", "AddressLine": "",
        "Locality": "", "City": "", "PostalCode": "", "MapsURL": "", "GeneralNotes": "", "PanchangamRitualProfileJSON": "{}",
        "RecordState": "ACTIVE", "Version": 1, "CreatedAt": "", "CreatedBy": "fixture",
        "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": "",
    }])
    assert len(repository.list_rows("Clients")) == 1
    with pytest.raises(SheetSchemaError, match="extra columns"):
        repository.append_rows("Clients", [{"ClientID": str(uuid4()), "Unexpected": "value"}])


def test_schema_headers_are_exact_and_ordered() -> None:
    schema = SheetSchema()
    with pytest.raises(SheetSchemaError, match="column drift"):
        schema.validate_headers("Clients", ["FamilyName", "ClientID"])


def test_workbook_gate_rejects_enum_and_foreign_key_drift() -> None:
    schema = SheetSchema()
    workbook = {name: {"columns": columns, "rows": []} for name, columns in schema.worksheets.items()}
    client = {column: None for column in schema.worksheets["Clients"]}
    client.update({"ClientID": str(uuid4()), "RecordState": "NOT_A_RECORD_STATE"})
    workbook["Clients"]["rows"] = [client]
    with pytest.raises(SheetSchemaError, match="unknown recordStates"):
        schema.validate_workbook(workbook)

    client["RecordState"] = "ACTIVE"
    event = {column: None for column in schema.worksheets["Events"]}
    event.update({"EventID": str(uuid4()), "ClientID": str(uuid4())})
    workbook["Events"]["rows"] = [event]
    with pytest.raises(SheetSchemaError, match="foreign-key violation"):
        schema.validate_workbook(workbook)


def test_workbook_gate_rejects_duplicate_active_composite_keys() -> None:
    schema = SheetSchema()
    workbook = {name: {"columns": columns, "rows": []} for name, columns in schema.worksheets.items()}
    rows = []
    for contact_id in (uuid4(), uuid4()):
        row = {column: None for column in schema.worksheets["ClientContacts"]}
        row.update({"ClientContactID": str(contact_id), "ClientID": "client-1", "NormalizedValue": "+919000000001", "ContactType": "PHONE", "RecordState": "ACTIVE"})
        rows.append(row)
    workbook["ClientContacts"]["rows"] = rows
    with pytest.raises(SheetSchemaError, match=r"ClientID\+NormalizedValue"):
        schema.validate_workbook(workbook)


def test_row_mapper_has_explicit_models_for_core_records() -> None:
    mapped = RowMapper().parse("ClientContacts", {
        "ClientContactID": str(uuid4()), "ClientID": str(uuid4()), "ContactType": "EMAIL",
        "Label": "Primary", "ContactValue": "fictional@example.test", "NormalizedValue": "fictional@example.test",
        "IsPrimary": "TRUE", "WhatsAppEnabled": "FALSE", "RecordState": "ACTIVE", "Version": 1,
    })
    assert mapped.contact_type.value == "EMAIL"


def test_row_mapper_rejects_invalid_contract_enum_values() -> None:
    with pytest.raises(ValueError):
        RowMapper().parse("Tasks", {
            "TaskID": str(uuid4()), "RelatedEntityType": "NOT_A_TARGET", "RelatedEntityID": None,
            "Title": "Fictional task", "DueAtUTC": None, "Timezone": None, "AssignedUserID": None,
            "TaskStatus": "OPEN", "IsBlocking": "FALSE", "WaitingOn": None, "Note": None, "Version": 1,
            "CreatedAt": None, "CreatedBy": None, "UpdatedAt": None, "UpdatedBy": None, "DeletedAt": None,
        })


def test_row_mapper_registry_covers_every_authoritative_worksheet() -> None:
    assert set(ROW_MODELS) == set(SheetSchema().worksheets)
