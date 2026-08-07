import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_contract_validator() -> None:
    result = subprocess.run([sys.executable, str(ROOT / "scripts/validate_contracts.py")], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert "contracts: OK" in result.stdout


def test_bootstrap_and_schema_verifier(tmp_path: Path) -> None:
    plan = tmp_path / "workbook.json"
    subprocess.run([sys.executable, str(ROOT / "scripts/bootstrap_sheets.py"), "--output", str(plan)], cwd=ROOT, check=True)
    result = subprocess.run([sys.executable, str(ROOT / "scripts/verify_sheets.py"), "--input", str(plan)], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert "schema verification: OK" in result.stdout
