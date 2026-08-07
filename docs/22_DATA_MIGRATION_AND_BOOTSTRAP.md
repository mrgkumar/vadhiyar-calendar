# Data Migration and Bootstrap — v1.2

## Goal

Move current operational data into the new structured model without requiring perfect cleanup before first use.

Priority data:
1. current/high-value clients;
2. active purohits;
3. next 30–90 days of ceremonies;
4. important recurring families/series;
5. known contact details and locations.

## Principle

```text
source data
   ↓
parse/normalize
   ↓
DRY RUN
   ├── valid
   ├── incomplete
   ├── duplicates
   ├── warnings
   └── errors
   ↓
human review
   ↓
explicit APPLY
   ↓
audit + sync
```

Dry run performs zero core writes.

## Recommended CLI

Codex should implement a reusable tool such as:

```bash
python scripts/import_legacy_data.py preview --input migration/
python scripts/import_legacy_data.py apply --plan build/migration-plan.json
python scripts/import_legacy_data.py verify
```

Exact CLI may differ, but preview/apply/verify separation is mandatory.

Credential-free harness currently provided by this repository:

```bash
python scripts/migrate_legacy.py --input legacy.json --output migration-preview.json
python scripts/migrate_legacy.py --input legacy.json --output migration-apply-report.json --apply
python scripts/verify_migration.py --workbook workbook-export.json --report migration-apply-report.json
```

The harness does not connect to or mutate Google Sheets. Its `--apply` mode
exercises the in-memory repository seam; live authoritative apply and
verification remain Phase 0B/production setup work.

## Supported source forms

At least one practical structured format:
- CSV files;
- Google Sheet export;
- normalized JSON.

Do not make direct ad-hoc editing of protected production sheets the migration method.

## Matching and duplicates

Clients:
- normalized primary phone is a strong match signal;
- name/family/locality are warning signals, not sufficient unique identity by themselves.

Colleagues:
- normalized phone/email + name.

Events:
- no automatic merge based only on title/date;
- explicit source key or user review preferred.

## Incomplete records

Examples:
- client missing email: fine;
- client missing usable phone: `INCOMPLETE`, review;
- event missing location: allowed if `LocationPending=TRUE`, attention;
- assignment unknown: event coverage becomes UNASSIGNED/PENDING;
- client confirmation unknown: `UNKNOWN`.

Do not fabricate values to make import pass.

## Recurring families

For known recurrence:
- create EventSeries;
- preview generated dates;
- do not backfill large historical series unless needed;
- migrate current/future operational occurrences separately where useful.

## v1.1 schema migration

If a v1.1 workbook already exists:
1. make backup copy;
2. validate v1.1 schema;
3. generate migration plan;
4. create v1.2 columns/sheets;
5. map enums;
6. recalculate derived state;
7. verify row counts/foreign keys;
8. switch `SchemaVersion` only after verification.

Mapping:
- event `Status` → `LifecycleStatus`;
- `ACCEPTED` → `CONFIRMED`;
- `DECLINED` → `UNAVAILABLE`;
- tasks EventID → polymorphic EVENT target;
- client confirmation defaults UNKNOWN;
- coverage/readiness server-recalculated.

## Import report

Produce:
- source rows;
- creates;
- updates;
- skips;
- duplicates needing review;
- incomplete records;
- warnings;
- errors;
- applied RequestID/batch ID;
- verification result.

## Rollback

Before apply:
- backup production workbook;
- record dataset generation/schema version.

For MVP, rollback may restore the workbook backup plus invalidate browser dataset generation so clients re-bootstrap.

## Acceptance
Migration is acceptable only when:
- dry run is reproducible;
- no core writes occur during preview;
- apply is explicit;
- duplicate handling is visible;
- incomplete records remain visible;
- audit/sync evidence exists;
- verify detects broken foreign keys/enums/duplicate IDs.
