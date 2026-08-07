#!/usr/bin/env python3
"""Credential-free schema bootstrap plan; live application is intentionally deferred."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--apply", action="store_true", help="Reserved for the future authenticated adapter")
    args = parser.parse_args()
    schema = yaml.safe_load((ROOT / "contracts/sheet_schema.yaml").read_text())
    if args.apply:
        raise SystemExit("live Sheets bootstrap is Phase 0B and requires Google credentials")
    args.output.write_text(json.dumps({"worksheets": {name: {"columns": columns, "rows": []} for name, columns in schema["worksheets"].items()}}, indent=2) + "\n")
    print(f"wrote credential-free bootstrap plan to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
