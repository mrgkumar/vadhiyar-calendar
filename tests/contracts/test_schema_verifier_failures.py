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


def test_schema_verifier_allows_repeated_foreign_keys_but_checks_primary_ids(tmp_path: Path) -> None:
    plan = tmp_path / "workbook.json"
    subprocess.run([sys.executable, str(ROOT / "scripts/bootstrap_sheets.py"), "--output", str(plan)], cwd=ROOT, check=True)
    workbook = json.loads(plan.read_text())
    client_id = "11111111-1111-1111-1111-111111111111"
    client = {column: "" for column in workbook["worksheets"]["Clients"]["columns"]}
    client.update({"ClientID": client_id, "RecordState": "ACTIVE"})
    contact_rows = []
    for contact_id in ("22222222-2222-2222-2222-222222222222", "33333333-3333-3333-3333-333333333333"):
        contact = {column: "" for column in workbook["worksheets"]["ClientContacts"]["columns"]}
        contact.update({"ClientContactID": contact_id, "ClientID": client_id, "ContactType": "PHONE", "ContactValue": contact_id, "RecordState": "ACTIVE"})
        contact_rows.append(contact)
    workbook["worksheets"]["Clients"]["rows"] = [client]
    workbook["worksheets"]["ClientContacts"]["rows"] = contact_rows
    plan.write_text(json.dumps(workbook))
    result = subprocess.run([sys.executable, str(ROOT / "scripts/verify_sheets.py"), "--input", str(plan)], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout


def test_schema_verifier_checks_polymorphic_task_targets(tmp_path: Path) -> None:
    plan = tmp_path / "workbook.json"
    subprocess.run([sys.executable, str(ROOT / "scripts/bootstrap_sheets.py"), "--output", str(plan)], cwd=ROOT, check=True)
    workbook = json.loads(plan.read_text())
    task = {column: "" for column in workbook["worksheets"]["Tasks"]["columns"]}
    task.update({"TaskID": "11111111-1111-1111-1111-111111111111", "RelatedEntityType": "EVENT", "RelatedEntityID": "22222222-2222-2222-2222-222222222222", "TaskStatus": "OPEN"})
    workbook["worksheets"]["Tasks"]["rows"] = [task]
    plan.write_text(json.dumps(workbook))
    result = subprocess.run([sys.executable, str(ROOT / "scripts/verify_sheets.py"), "--input", str(plan)], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 1
    assert "Tasks.RelatedEntityID" in result.stdout


def test_schema_verifier_checks_authorization_and_contact_uniqueness(tmp_path: Path) -> None:
    plan = tmp_path / "workbook.json"
    subprocess.run([sys.executable, str(ROOT / "scripts/bootstrap_sheets.py"), "--output", str(plan)], cwd=ROOT, check=True)
    workbook = json.loads(plan.read_text())
    client_id = "11111111-1111-1111-1111-111111111111"
    client = {column: "" for column in workbook["worksheets"]["Clients"]["columns"]}
    client.update({"ClientID": client_id, "RecordState": "ACTIVE"})
    user = {column: "" for column in workbook["worksheets"]["Users"]["columns"]}
    user.update({"UserID": "22222222-2222-2222-2222-222222222222", "GoogleSubject": "same-subject", "Role": "ADMIN"})
    second_user = {**user, "UserID": "33333333-3333-3333-3333-333333333333"}
    contact = {column: "" for column in workbook["worksheets"]["ClientContacts"]["columns"]}
    contact.update({"ClientContactID": "44444444-4444-4444-4444-444444444444", "ClientID": client_id,
                    "ContactType": "PHONE", "NormalizedValue": "+919000000001", "IsPrimary": True, "RecordState": "ACTIVE"})
    second_contact = {**contact, "ClientContactID": "55555555-5555-5555-5555-555555555555"}
    workbook["worksheets"]["Clients"]["rows"] = [client]
    workbook["worksheets"]["Users"]["rows"] = [user, second_user]
    workbook["worksheets"]["ClientContacts"]["rows"] = [contact, second_contact]
    plan.write_text(json.dumps(workbook))
    result = subprocess.run([sys.executable, str(ROOT / "scripts/verify_sheets.py"), "--input", str(plan)], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 1
    assert "Users.GoogleSubject" in result.stdout
    assert "ClientID+NormalizedValue" in result.stdout
    assert "multiple primary contacts" in result.stdout


def test_schema_verifier_checks_queue_and_idempotency_keys(tmp_path: Path) -> None:
    plan = tmp_path / "workbook.json"
    subprocess.run([sys.executable, str(ROOT / "scripts/bootstrap_sheets.py"), "--output", str(plan)], cwd=ROOT, check=True)
    workbook = json.loads(plan.read_text())
    event_id = "11111111-1111-1111-1111-111111111111"
    event = {column: "" for column in workbook["worksheets"]["Events"]["columns"]}
    event.update({"EventID": event_id, "ClientID": "22222222-2222-2222-2222-222222222222", "LifecycleStatus": "TENTATIVE", "ClientConfirmationStatus": "UNKNOWN", "AssistantCoverageStatus": "NOT_REQUIRED", "ReadinessStatus": "NOT_EVALUATED", "OccurrenceSource": "MANUAL", "RecordState": "ACTIVE"})
    queue = {column: "" for column in workbook["worksheets"]["CalendarSyncQueue"]["columns"]}
    queue.update({"QueueID": "33333333-3333-3333-3333-333333333333", "EventID": event_id, "Operation": "CREATE", "Status": "PENDING"})
    second_queue = {**queue, "QueueID": "44444444-4444-4444-4444-444444444444"}
    processed = {column: "" for column in workbook["worksheets"]["ProcessedRequests"]["columns"]}
    processed.update({"RequestID": "55555555-5555-5555-5555-555555555555", "EntityType": "Events", "EntityID": event_id})
    second_processed = {**processed, "EntityID": "66666666-6666-6666-6666-666666666666"}
    workbook["worksheets"]["Events"]["rows"] = [event]
    workbook["worksheets"]["CalendarSyncQueue"]["rows"] = [queue, second_queue]
    workbook["worksheets"]["ProcessedRequests"]["rows"] = [processed, second_processed]
    plan.write_text(json.dumps(workbook))
    result = subprocess.run([sys.executable, str(ROOT / "scripts/verify_sheets.py"), "--input", str(plan)], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 1
    assert "CalendarSyncQueue" in result.stdout
    assert "ProcessedRequests.RequestID" in result.stdout


def test_schema_verifier_uses_the_backend_workbook_gate_for_foreign_keys(tmp_path: Path) -> None:
    plan = tmp_path / "workbook.json"
    subprocess.run([sys.executable, str(ROOT / "scripts/bootstrap_sheets.py"), "--output", str(plan)], cwd=ROOT, check=True)
    workbook = json.loads(plan.read_text())
    contact = {column: "" for column in workbook["worksheets"]["ClientContacts"]["columns"]}
    contact.update({"ClientContactID": "11111111-1111-1111-1111-111111111111", "ClientID": "22222222-2222-2222-2222-222222222222", "ContactType": "PHONE", "RecordState": "ACTIVE"})
    workbook["worksheets"]["ClientContacts"]["rows"] = [contact]
    plan.write_text(json.dumps(workbook))
    result = subprocess.run([sys.executable, str(ROOT / "scripts/verify_sheets.py"), "--input", str(plan)], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 1
    assert "foreign-key violation: ClientContacts.ClientID" in result.stdout
