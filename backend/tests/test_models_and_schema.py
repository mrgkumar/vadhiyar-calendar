from uuid import uuid4

import pytest

from app.models.enums import EventLifecycleStatus, Role
from app.models.records import ClientContactRow
from app.repositories.row_mapper import RowMapper
from app.repositories.sheet_schema import InMemorySheetRepository, SheetSchema, SheetSchemaError


def test_backend_enums_are_loaded_from_contract_values() -> None:
    assert [member.value for member in Role] == ["ADMIN", "ASSISTANT"]
    assert EventLifecycleStatus.CONFIRMED.value == "CONFIRMED"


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
        "Locality": "", "City": "", "PostalCode": "", "MapsURL": "", "GeneralNotes": "",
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


def test_row_mapper_has_explicit_models_for_core_records() -> None:
    mapped = RowMapper().parse("ClientContacts", {
        "ClientContactID": str(uuid4()), "ClientID": str(uuid4()), "ContactType": "EMAIL",
        "Label": "Primary", "ContactValue": "fictional@example.test", "NormalizedValue": "fictional@example.test",
        "IsPrimary": "TRUE", "WhatsAppEnabled": "FALSE", "RecordState": "ACTIVE", "Version": 1,
    })
    assert mapped.contact_type.value == "EMAIL"
