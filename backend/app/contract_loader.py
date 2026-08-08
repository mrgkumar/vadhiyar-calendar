from __future__ import annotations

from pathlib import Path


def contract_path(relative_path: str) -> Path:
    """Locate a shared contract in checkout and container layouts."""
    requested = Path(relative_path)
    for parent in Path(__file__).resolve().parents:
        candidate = parent / "contracts" / requested
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(f"shared contract not found: {relative_path}")
