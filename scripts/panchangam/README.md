# Vakya Panchangam adapter

This adapter loads the canonical Vakya source modules from the separately
maintained repository and exports normalized `PanchangamDates`-compatible rows.
It is an import/source tool, not a browser-side astronomy calculator.

The default location profile is **Thanjavur, Tamil Nadu, India** using
`Asia/Kolkata`. Override it only when an explicit location profile has been
selected.

## Export a source window

```bash
node scripts/panchangam/vakya_adapter.mjs \
  --root /home/ganesh/Documents/Research/vakiya_panchangam \
  --start 2027-07-18 \
  --end 2027-07-31 \
  --source-version v24.12.0 \
  --source-revision local-working-tree \
  --location-profile-id vakya-thanjavur \
  --output /tmp/vakya-panchangam.json
```

The output uses the physical `PanchangamDates` column names and includes a
`provenance` object for review. It is not authoritative until it passes the
controlled preview and explicit approval path.

## Run adapter tests

```bash
node --test --test-reporter=spec scripts/panchangam/vakya_adapter.test.mjs
```

## Current boundary

- The adapter uses Vakya v0.17 source modules and the Panchanga interval API.
- The imported rows default to `Verified: false` and `RecordState: INCOMPLETE`.
- The backend import path accepts the adapter's sheet-style columns and still
  applies the normal admin, idempotency, preview, and audit rules.
- This phase does not yet write to Google Sheets, auto-approve dates, or
  generate EventSeries occurrences.

