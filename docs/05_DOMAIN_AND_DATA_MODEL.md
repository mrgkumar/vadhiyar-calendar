# Domain and Data Model — v1.2

## 1. Entity relationship view

```mermaid
erDiagram
    USERS ||--o| COLLEAGUES : "may link"

    CLIENTS ||--o{ CLIENT_CONTACTS : has
    CLIENTS ||--o{ CLIENT_IMPORTANT_DATES : has
    COLLEAGUES ||--o{ COLLEAGUE_CONTACTS : has

    CLIENTS ||--o{ EVENTS : books
    EVENT_TYPES ||--o{ EVENTS : classifies
    EVENT_SERIES ||--o{ EVENTS : generates
    PANCHANGAM_DATES }o--o{ EVENT_SERIES : "reference matching"

    EVENTS ||--o{ EVENT_ASSIGNMENTS : has
    COLLEAGUES ||--o{ EVENT_ASSIGNMENTS : receives

    EVENTS ||--o{ DETECTED_CONFLICTS : primary_event
    CONFLICT_RULES ||--o{ DETECTED_CONFLICTS : detects

    USERS ||--o{ TASKS : assigned
    USERS ||--o{ OUTREACH_LOG : launches

    EVENTS ||--o{ CALENDAR_SYNC_QUEUE : projects
    USERS ||--o{ AUDIT_LOG : performs
```

Tasks are polymorphic and may point to Event, Client, Assignment, IntakeRequest, or no entity.

## 2. Identity and metadata

All mutable business records use application UUIDs and:

```text
Version
CreatedAt
CreatedBy
UpdatedAt
UpdatedBy
DeletedAt
```

Email is not an identity key. Google `sub` is the login identity.

## 3. Record state

Long-lived master records may use:

```text
DRAFT
INCOMPLETE
ACTIVE
INACTIVE
ARCHIVED
```

This is distinct from event lifecycle.

## 4. Clients

Client/family account with:
- display/family name;
- preferred language/channel;
- address/map;
- notes;
- record state;
- multiple contacts;
- important dates;
- ceremony history.

Optional Panchangam ritual context is stored as a structured
`PanchangamRitualProfileJSON` value on the client record. It supports family
tradition and, only when a ritual workflow explicitly requires it,
purpose-gated lineage or birth-star details. A complete horoscope is not part
of the default client model. The backend rejects lineage values unless the
profile explicitly sets `requiresLineageDetails` to true.

Arbitrary admin-defined custom fields are deferred.

## 5. Colleagues

Purohits, assistants, coordinators:
- role description;
- seniority;
- area;
- notes;
- record state;
- contacts;
- optional application-user linkage.

## 6. EventTypes

Controlled master data such as Gṛhapraveśam, Upanayanam, Śrāddham, Satyanārāyaṇa Pūjā, Ganapati Homam, etc.

MVP fields:
- name;
- default duration;
- default preparation note;
- default requirements;
- sort order/state.

This is intentionally lighter than a full template engine.

## 7. EventSeries

Defines recurrence intent and defaults.

Supported recurrence modes:

```text
NONE
GREGORIAN_MONTHLY_DAY
GREGORIAN_ANNUAL_DATE
CUSTOM_INTERVAL
PANCHANGAM_AMAVASYA
PANCHANGAM_NAKSHATRA
PANCHANGAM_TITHI
```

A series also stores:
- generation horizon;
- defaults;
- series health;
- last generation/calculation timestamps.

## 8. PanchangamDates

Normalized curated reference rows imported from a maintained Google Sheet.

Key fields:
- Gregorian date;
- timezone;
- Panchangam profile and calendar tradition;
- Vara / weekday;
- māsa;
- paksha;
- tithi;
- nakshatra;
- Amavasya flag;
- source label/version/revision;
- source-provided sunrise and sunset;
- source-provided Tithi/Nakshatra boundaries, Yoga, and Karana;
- sunrise-to-next-sunrise Panchangam day boundaries;
- source warnings and boundary audit metadata;
- verification/import metadata.

The app does **not** calculate astronomical Panchangam values.

## 9. Events

Each operational occurrence is an independent Event.

### 9.1 Lifecycle

```text
INQUIRY
TENTATIVE
CONFIRMED
COMPLETED
CANCELLED
```

Lifecycle answers: **where is this ceremony in its business/operational life?**

### 9.2 Client confirmation

```text
UNKNOWN
PENDING
CONFIRMED
NEEDS_FOLLOW_UP
CANCELLED_BY_CLIENT
```

Client confirmation answers: **has the client/family confirmed the current material details?**

### 9.3 Assistant coverage

Server-derived:

```text
NOT_REQUIRED
UNASSIGNED
PENDING
CONFIRMED
AT_RISK
```

Assistant coverage answers: **is required collaborator coverage secured?**

It is derived from:
- expected coverage requirements;
- assignment rows;
- assignment response states;
- operational assignment conflicts.

The expected requirement is persisted as the authoritative `Events.CoverageRequired`
field (and `EventSeries.DefaultCoverageRequired` for generated occurrences).
`NOT_REQUIRED` is therefore an explicit input/series default, never an inference
from an empty assignment list.

A ceremony cannot enter `CONFIRMED` without a valid end time and either a
location or explicit `LocationPending = TRUE`; Calendar projection choice and
coverage requirement are explicit inputs at that boundary.

### 9.4 Readiness

Server-derived:

```text
NOT_EVALUATED
INCOMPLETE
AT_RISK
READY
```

Readiness answers: **is this upcoming ceremony operationally ready?**

Readiness stores:
- status;
- reason-code array;
- human explanation;
- `LastOperationalCalculatedAt`.

No numeric readiness percentage in MVP.

### 9.5 Occurrence provenance

Generated occurrences carry:
- `OccurrenceSource = SERIES_GENERATED`;
- `OccurrenceKey`;
- `GeneratedFromSeriesVersion`;
- `OccurrenceOverride`.

Manual events use `OccurrenceSource = MANUAL`.

Editing a generated occurrence can mark it `OccurrenceOverride = TRUE` so regeneration will not overwrite the one-off exception.

## 10. EventAssignments

Many-to-many Event ↔ Colleague.

Statuses:

```text
PENDING
CONFIRMED
NEEDS_CLARIFICATION
UNAVAILABLE
COMPLETED
```

A user's “decline” action maps to `UNAVAILABLE`; an “accept” action maps to `CONFIRMED`.

Assistant edits:
- own `AssignmentStatus`;
- own `AssistantNote`.

## 11. Tasks

Polymorphic operational follow-up.

Statuses:

```text
OPEN
IN_PROGRESS
WAITING
DONE
CANCELLED
```

Related entity types:

```text
EVENT
CLIENT
ASSIGNMENT
INTAKE
NONE
```

`WAITING` is used when the next action depends on somebody/something else.

## 12. Operational conflict model

### ConflictRules
Configurable detection policy:
- type;
- enabled;
- threshold/configuration;
- version.

### DetectedConflicts
Materialized explainable operational risk:
- primary Event;
- optional related Event;
- optional Colleague;
- type;
- severity;
- reason;
- suggested action;
- state;
- detection timestamp;
- rule/version provenance.

Types:

```text
ASSIGNMENT_OVERLAP
LEAD_OVERLAP
TIME_BUFFER
COVERAGE_GAP
```

Statuses:

```text
OPEN
ACKNOWLEDGED
RESOLVED
DISMISSED
```

These are **business warnings**, not optimistic-concurrency errors.

## 13. OutreachLog

Append-only record that a user launched a communication action.

Channels:

```text
WHATSAPP
PHONE
EMAIL
```

It does not claim:
- message delivery;
- call connection;
- client response.

The latest outreach record may be summarized on client/event screens and Command Center.

## 14. Series Health

Series health:

```text
NOT_EVALUATED
HEALTHY
WARNING
ERROR
```

Examples of problems:
- no next expected occurrence generated;
- Panchangam source coverage shorter than desired horizon;
- source validation failure;
- rule-change reconciliation pending.

## 15. Readiness derivation

Authoritative readiness is recalculated server-side after relevant accepted mutations.

Typical reason codes:

```text
LIFECYCLE_NOT_CONFIRMED
CLIENT_CONFIRMATION_PENDING
CLIENT_FOLLOW_UP_REQUIRED
LOCATION_PENDING
DURATION_PENDING
ASSIGNMENT_UNASSIGNED
ASSIGNMENT_CONFIRMATION_PENDING
ASSIGNMENT_COVERAGE_AT_RISK
OVERDUE_BLOCKING_TASK
OPEN_CRITICAL_OPERATIONAL_CONFLICT
SYNC_REVIEW_REQUIRED
```

Suggested logic:

```text
if lifecycle is not CONFIRMED:
    NOT_EVALUATED or INCOMPLETE

elif mandatory operational data missing:
    INCOMPLETE

elif client confirmation not CONFIRMED:
    AT_RISK

elif assistant coverage in UNASSIGNED/PENDING/AT_RISK:
    AT_RISK

elif blocking overdue tasks or critical operational conflicts:
    AT_RISK

else:
    READY
```

Whether a task is “blocking” is explicit task metadata/configuration, not inferred from title text.

## 16. Material event change

A material change includes:
- date;
- start/end time or duration;
- location;
- ceremony type;
- required coverage.

For a confirmed upcoming event, a material change must:
1. increment event version;
2. recalculate readiness;
3. recompute assignment/operational conflicts;
4. queue Calendar projection update if enabled;
5. by default set `ClientConfirmationStatus = NEEDS_FOLLOW_UP` for date/time/location/type changes;
6. retain assignment confirmations unless the changed detail invalidates coverage; in that case surface review rather than silently changing individual responses;
7. create suggested next actions, not automatic messages.

## 17. Visibility

### Admin
All operational records allowed by archive filters.

### Assistant
- own colleague record;
- own assignments;
- assigned events;
- minimum relevant client summary/contact/location;
- assistant-visible notes;
- own tasks and assignment-specific warnings.

Internal admin notes, unrelated clients, and unrelated operational conflicts are excluded from assistant payloads.

Same-day grace access after completion/cancellation may be configured. Default v1.2 behavior: retain authorized summary through the local day, then revoke through sync tombstone.

## 18. Freshness

Derived records expose:
- `LastOperationalCalculatedAt` for event readiness/coverage;
- `DetectedAt` for operational risks;
- `LastCalculatedAt` and `LastGeneratedAt` for series;
- local `LastSyncAt` for browser data.

The UI must distinguish “data is old” from “data is bad”.
