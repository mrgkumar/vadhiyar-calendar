import json

import pytest
import yaml

from scripts.backup_workbook import ROOT, create_backup
from scripts.restore_workbook import validate_backup


def empty_workbook() -> dict[str, object]:
    schema = yaml.safe_load((ROOT / "contracts/sheet_schema.yaml").read_text())
    return {"worksheets": {name: {"columns": columns, "rows": []} for name, columns in schema["worksheets"].items()}}


def test_backup_is_checksum_bound_and_restore_validates_payload() -> None:
    backup = create_backup(empty_workbook())
    assert validate_backup(json.loads(json.dumps(backup))) == backup["workbook"]


def test_restore_rejects_tampered_payload() -> None:
    backup = create_backup(empty_workbook())
    backup["workbook"]["worksheets"]["Clients"]["rows"].append({"ClientID": "tampered"})
    with pytest.raises(ValueError, match="checksum"):
        validate_backup(backup)
