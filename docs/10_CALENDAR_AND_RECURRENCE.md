# Calendar, Panchangam Reference, and Recurrence — v1.2

## 1. Calendar boundary

Google Sheets remains the ceremony source of truth.

```mermaid
flowchart LR
    EVENT[Authoritative Event] --> Q[CalendarSyncQueue]
    Q --> GC[Google Calendar]
```

Calendar failures:
- never roll back or delete the core Event;
- remain visible in Command Center;
- retry through the existing outbox behavior.

Direct external Calendar edits are not authoritative.

## 2. Recurrence architecture

```mermaid
flowchart TB
    SERIES[EventSeries]
    G[Gregorian rules]
    P[Panchangam reference rules]
    SRC[Maintained Panchangam Google Sheet]
    NORM[PanchangamDates]
    GEN[Occurrence generator]
    EVT[Independent Events]

    SERIES --> G --> GEN
    SERIES --> P --> GEN
    SRC -->|controlled import| NORM --> P
    GEN --> EVT
```

## 3. Supported recurrence modes

```text
NONE
GREGORIAN_MONTHLY_DAY
GREGORIAN_ANNUAL_DATE
CUSTOM_INTERVAL
PANCHANGAM_AMAVASYA
PANCHANGAM_NAKSHATRA
PANCHANGAM_TITHI
```

These are the only normative MVP modes.

## 4. Panchangam source philosophy

The MVP does **not** calculate:
- sunrise;
- tithi boundaries;
- nakshatra boundaries;
- adhika māsa;
- astronomical positions.

The maintained source is responsible for selecting/representing the Gregorian observance date.

The application:
- imports;
- normalizes;
- validates;
- matches;
- generates.

If the source is ambiguous, the system surfaces an error. It must not invent a date.

## 5. Panchangam source columns

Minimum normalized source:

```text
GregorianDate
Timezone
Masa
Paksha
Tithi
Nakshatra
IsAmavasya
SourceLabel
SourceVersion
Verified
```

The importer may map different source headers into this canonical form.

## 6. Matching rules

### Amavasya

A series with:

```text
RecurrenceMode=PANCHANGAM_AMAVASYA
```

matches active verified rows where:

```text
IsAmavasya=TRUE
```

within series dates/horizon.

### Nakshatra

Config:

```json
{"nakshatra":"ROHINI"}
```

Matches normalized `Nakshatra`.

The source is expected to provide one authoritative observance date for each relevant cycle. Duplicate candidate dates in the same expected cycle are a validation/reconciliation problem rather than something the generator guesses through astronomy.

### Tithi / Shraddha

Config:

```json
{
  "masa":"SHRAVANA",
  "paksha":"KRISHNA",
  "tithi":"ASHTAMI"
}
```

Matches all three normalized fields.

The source determines the correct Gregorian observance day.

## 7. Generation horizon

Default:

```text
365 days
```

The effective horizon is the minimum of:
- configured series end date;
- system recurrence horizon;
- available verified Panchangam source coverage for Panchangam modes.

If source coverage is shorter than desired, series health becomes `WARNING`.

## 8. Occurrence keys

Generated occurrence key:

```text
<series-id>|<local-gregorian-date>
```

The backend enforces uniqueness inside an EventSeries.

## 9. Rule/source reconciliation safety

A change to a series rule or occurrence defaults must use the two-step
reconciliation flow:

1. `POST /event-series/{id}/reconciliation-preview` computes additions,
   removals, preserved overrides, and Series Health without authoritative
   writes.
2. `POST /event-series/{id}/reconcile` applies only when the caller supplies
   the preview fingerprint, matching series version, and explicit approval.

The apply operation is idempotent and transactional. Non-overridden removed
occurrences become tombstones; occurrence overrides are retained even when the
new rule no longer matches them. A stale or mismatched preview fails with
`RECURRENCE_RECONCILIATION_REQUIRED`.

Re-running generation therefore does not create duplicates.

## 9. Generated occurrence provenance

Generated Event fields:

```text
OccurrenceSource=SERIES_GENERATED
GeneratedFromSeriesVersion=<version>
OccurrenceOverride=FALSE
```

Manual event:

```text
OccurrenceSource=MANUAL
```

## 10. One-off exception

Editing a generated occurrence in a way intended to differ from the series marks:

```text
OccurrenceOverride=TRUE
```

The generator must preserve it.

The UI should say:

> This occurrence differs from its series. Future regeneration will preserve this exception.

## 11. Rule edits and reconciliation

Rule edits are separate from occurrence edits.

When an active series rule changes:

```text
old generated future set
        │
        ▼
compare with new expected set
        │
        ├── unchanged → keep
        ├── overridden → preserve
        ├── no longer expected → propose cancellation/removal
        └── newly expected → propose creation
```

No destructive reconciliation occurs silently.

Admin sees a preview and confirms.

## 12. Material occurrence edits

A date/time/location/type edit to an upcoming confirmed occurrence triggers:
- readiness recalculation;
- conflict recalculation;
- Calendar update queue;
- client confirmation `NEEDS_FOLLOW_UP` by default for externally material changes;
- next-action suggestions.

It does not automatically send a WhatsApp message.

## 13. Series Health

Statuses:

```text
NOT_EVALUATED
HEALTHY
WARNING
ERROR
```

Minimum checks:
- reference source valid;
- source coverage adequate;
- next expected occurrence exists;
- occurrence generation completed through effective horizon;
- no unreconciled series-rule change.

Typical reason codes:

```text
SOURCE_COVERAGE_SHORT
SOURCE_INVALID
NO_FUTURE_OCCURRENCE
GENERATION_BEHIND_HORIZON
RECONCILIATION_REQUIRED
DUPLICATE_SOURCE_CANDIDATE
```

## 14. Expected-occurrence sanity windows

The generator may use broad, non-astronomical sanity expectations only to detect obvious failure:
- Amavasya/Nakshatra monthly rules should normally have a future candidate within a configurable broad monthly window;
- annual tithi should normally have a future candidate within source coverage spanning the next lunar year.

These checks may flag warnings; they must never choose a date.

## 15. Freshness

EventSeries displays:
- source version;
- last generated time;
- last calculated time;
- health.

Command Center surfaces stale/failed series.

## 16. Source update safety

When a new Panchangam source version is imported:
1. validate all rows;
2. keep old operational Events intact;
3. recalculate series expected sets;
4. produce reconciliation warnings where future generated dates differ;
5. require explicit admin reconciliation before destructive changes.

Historical completed occurrences are never rewritten merely because source data changed.

## 17. Calendar projection

Only eligible events are projected. Default eligibility:
- lifecycle `CONFIRMED`;
- `CalendarProjectionRequired=TRUE`;
- not soft-deleted.

Readiness does not need to be `READY` for the Calendar projection to exist; Calendar is a scheduling reminder, not a readiness certificate.
