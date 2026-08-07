import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_schema_verifier_reports_duplicate_ids(tmp_path: Path) -> None:
    plan = tmp_path / "workbook.json"
    subprocess.run([sys.executable, str(ROOT / "scripts/bootstrap_sheets.py"), "--output", str(plan)], cwd=ROOT, check=True)
    workbook = json.loads(plan.read_text())
    row = {column: "" for column in workbook["worksheets"]["Clients"]["columns"]}
    row.update({"ClientID": "11111111-1111-1111-1111-111111111111", "RecordState": "ACTIVE"})
    workbook["worksheets"]["Clients"]["rows"] = [row, dict(row)]
    plan.write_text(json.dumps(workbook))
    result = subprocess.run([sys.executable, str(ROOT / "scripts/verify_sheets.py"), "--input", str(plan)], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 1
    assert "duplicate active ID" in result.stdout


def test_schema_verifier_reports_duplicate_panchangam_source_keys(tmp_path: Path) -> None:
    plan = tmp_path / "workbook.json"
    subprocess.run([sys.executable, str(ROOT / "scripts/bootstrap_sheets.py"), "--output", str(plan)], cwd=ROOT, check=True)
    workbook = json.loads(plan.read_text())
    row = {column: "" for column in workbook["worksheets"]["PanchangamDates"]["columns"]}
    row.update({"PanchangamDateID": "11111111-1111-1111-1111-111111111111", "GregorianDate": "2026-08-08", "Timezone": "Asia/Kolkata", "SourceVersion": "2026-v1", "RecordState": "ACTIVE"})
    workbook["worksheets"]["PanchangamDates"]["rows"] = [row, {**row, "PanchangamDateID": "22222222-2222-2222-2222-222222222222"}]
    plan.write_text(json.dumps(workbook))
    result = subprocess.run([sys.executable, str(ROOT / "scripts/verify_sheets.py"), "--input", str(plan)], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 1
    assert "PanchangamDates" in result.stdout and "active uniqueness violation" in result.stdout


def test_schema_verifier_checks_enum_values_for_their_specific_column(tmp_path: Path) -> None:
    plan = tmp_path / "workbook.json"
    subprocess.run([sys.executable, str(ROOT / "scripts/bootstrap_sheets.py"), "--output", str(plan)], cwd=ROOT, check=True)
    workbook = json.loads(plan.read_text())
    row = {column: "" for column in workbook["worksheets"]["Users"]["columns"]}
    row.update({"UserID": "11111111-1111-1111-1111-111111111111", "Role": "READY"})
    workbook["worksheets"]["Users"]["rows"] = [row]
    plan.write_text(json.dumps(workbook))
    result = subprocess.run([sys.executable, str(ROOT / "scripts/verify_sheets.py"), "--input", str(plan)], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 1
    assert "unknown roles value Role=READY" in result.stdout
