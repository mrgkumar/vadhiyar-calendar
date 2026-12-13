# Google Sheets Physical Schema — v1.2

## Workbook rules

- One production operational workbook.
- One worksheet per table.
- Row 1 contains exact immutable column names.
- No merged cells or blank rows inside data tables.
- Data sheets are protected from routine manual editing.
- Backend validates values and foreign keys.
- Append-only sheets must never be manually sorted.
- Human dashboards, if any, live in separate derived worksheets.
- Schema version is bumped for v1.2.

## Worksheet list

```text
SystemState
Users
Clients
ClientContacts
ClientImportantDates
Colleagues
ColleagueContacts
EventTypes
EventSeries
PanchangamDates
Events
EventAssignments
Tasks
ConflictRules
DetectedConflicts
OutreachLog
IntakeRequests
SyncChanges
ProcessedRequests
CalendarSyncQueue
AuditLog
```

## SystemState

```text
Key | Value | UpdatedAt
```

Required keys:

```text
CurrentChangeSeq
MinimumValidCursor
SchemaVersion
DatasetGeneration
DefaultTimezone
RecurrenceHorizonDays
PanchangamSourceVersion
ConflictRulesVersion
```

Default `RecurrenceHorizonDays` for MVP: `365`.

## Users

```text
UserID | GoogleSubject | Email | DisplayName | Role | ColleagueID |
Active | AuthorizationVersion | LastLoginAt |
Version | CreatedAt | CreatedBy | UpdatedAt | UpdatedBy | DeletedAt
```

`PanchangamRitualProfileJSON` is a controlled object, not an arbitrary custom
field bag. The current shape supports `familyTradition`, an explicit
`requiresLineageDetails` gate, optional gotra/pravara/Janma Nakshatra/Janma
Rashi values, and an optional previous annual observance date. Unknown keys
are rejected and a complete horoscope is never collected by default.

## Clients

```text
ClientID | DisplayName | FamilyName | PreferredLanguage |
PreferredContactMethod | AddressLine | Locality | City | PostalCode |
MapsURL | GeneralNotes | PanchangamRitualProfileJSON | RecordState |
Version | CreatedAt | CreatedBy | UpdatedAt | UpdatedBy | DeletedAt
```

## ClientContacts

```text
ClientContactID | ClientID | ContactType | Label | ContactValue |
NormalizedValue | IsPrimary | WhatsAppEnabled | RecordState |
Version | CreatedAt | CreatedBy | UpdatedAt | UpdatedBy | DeletedAt
```

## ClientImportantDates

```text
ClientImportantDateID | ClientID | Label | DateMode |
GregorianMonth | GregorianDay | LinkedEventSeriesID | Notes | RecordState |
Version | CreatedAt | CreatedBy | UpdatedAt | UpdatedBy | DeletedAt
```

MVP `DateMode`:

```text
GREGORIAN_ANNUAL
```

Panchangam-driven remembrance is modeled as an EventSeries rather than overloading ClientImportantDates.

## Colleagues

```text
ColleagueID | DisplayName | RoleDescription | Seniority | Area | Notes |
RecordState |
Version | CreatedAt | CreatedBy | UpdatedAt | UpdatedBy | DeletedAt
```

## ColleagueContacts

```text
ColleagueContactID | ColleagueID | ContactType | Label | ContactValue |
NormalizedValue | IsPrimary | WhatsAppEnabled | RecordState |
Version | CreatedAt | CreatedBy | UpdatedAt | UpdatedBy | DeletedAt
```

## EventTypes

```text
EventTypeID | Name | DefaultDurationMinutes | DefaultPreparationNote |
DefaultRequirements | RecordState | SortOrder |
Version | CreatedAt | CreatedBy | UpdatedAt | UpdatedBy | DeletedAt
```

## EventSeries

```text
EventSeriesID | ClientID | EventTypeID | Title |
RecurrenceMode | RecurrenceConfigJSON |
StartDate | EndDate | GenerationHorizonDate |
DefaultStartTime | DefaultDurationMinutes | DefaultLocation |
DefaultMapsURL | DefaultRequirements | DefaultCoverageRequired |
SeriesHealthStatus | SeriesHealthReasonJSON |
LastGeneratedAt | LastCalculatedAt | RecordState |
Version | CreatedAt | CreatedBy | UpdatedAt | UpdatedBy | DeletedAt
```

`RecurrenceConfigJSON` examples:

```json
{"dayOfMonth":12}
{"month":8,"day":15}
{"intervalDays":30}
{}
{"nakshatra":"ROHINI"}
{"masa":"SHRAVANA","paksha":"KRISHNA","tithi":"ASHTAMI"}
```

Canonical domain vocabulary for māsa/tithi/nakshatra must be defined by the Panchangam source import mapping, not ad-hoc user text.

## PanchangamDates

```text
PanchangamDateID | GregorianDate | Timezone | PanchangamProfileID | CalendarTradition | Vara |
Masa | Paksha | Tithi | TithiStartLocal | TithiEndLocal | Nakshatra |
NakshatraStartLocal | NakshatraEndLocal | Yoga | Karana | IsAmavasya |
SourceLabel | SourceVersion | SourceRevision | SunriseLocal | SunsetLocal |
PanchangamDayStartLocal | PanchangamDayEndLocal | SourceWarningJSON | BoundaryAuditJSON |
RahuKalamJSON | YamagandamJSON | GulikaKalamJSON |
DurmuhurthamJSON | VarjyamJSON | AbhijitJSON |
Verified | ImportedAt | RecordState |
Version | CreatedAt | CreatedBy | UpdatedAt | UpdatedBy | DeletedAt
```

The three profile-sensitive window columns contain `{}` unless the curated
source explicitly supplies a matching `profileId` with `profileSpecific: true`.
Imported windows carry an explanation and are never presented as universally
auspicious. The adapter does not calculate or fill missing windows.

Unique active constraint:

```text
GregorianDate + Timezone + PanchangamProfileID + SourceVersion
```

The profile identifies the maintained location/tradition context. `SourceRevision`
pins the exact source export or repository revision used for the import.
`SunriseLocal` and `SunsetLocal` are source-provided local times; the application
does not infer astronomical boundaries.

## Events

```text
EventID | EventSeriesID | OccurrenceKey |
OccurrenceSource | OccurrenceOverride | GeneratedFromSeriesVersion |
ClientID | EventTypeID | Title |
StartDateTimeUTC | EndDateTimeUTC | Timezone |
Location | LocationPending | MapsURL |
LifecycleStatus |
ClientConfirmationStatus |
AssistantCoverageStatus | CoverageRequired |
ReadinessStatus | ReadinessReasonJSON | LastOperationalCalculatedAt |
Requirements | AssistantVisibleNotes | InternalNotes |
CalendarProjectionRequired | CalendarEventID | CalendarSyncStatus |
Version | CreatedAt | CreatedBy | UpdatedAt | UpdatedBy | DeletedAt
```

Rules:
- `OccurrenceKey` unique within a series.
- `CoverageRequired` is authoritative input to the server-derived coverage
  state; it must be explicitly set for new ceremonies. `NOT_REQUIRED` is not
  inferred from the absence of assignments.
- derived columns `AssistantCoverageStatus`, `ReadinessStatus`, `ReadinessReasonJSON`, `LastOperationalCalculatedAt` are server-managed.
- generated occurrence edits that must survive regeneration set `OccurrenceOverride = TRUE`.

## EventAssignments

```text
AssignmentID | EventID | ColleagueID | AssignedRole |
AssignmentStatus | AssistantNote | AssignedAt | RespondedAt |
Version | CreatedAt | CreatedBy | UpdatedAt | UpdatedBy | DeletedAt
```

Unique active constraint:

```text
EventID + ColleagueID
```

## Tasks

```text
TaskID | RelatedEntityType | RelatedEntityID |
Title | DueAtUTC | Timezone | AssignedUserID |
TaskStatus | IsBlocking | WaitingOn | Note |
Version | CreatedAt | CreatedBy | UpdatedAt | UpdatedBy | DeletedAt
```

Rules:
- `RelatedEntityID` blank only when type is `NONE`.
- relationship/authorization validated by backend.
- `IsBlocking` controls readiness impact; task title text does not.

## ConflictRules

```text
RuleID | Name | ConflictType | Enabled |
ThresholdMinutes | ConfigJSON | SortOrder |
Version | CreatedAt | CreatedBy | UpdatedAt | UpdatedBy | DeletedAt
```

Initial rule values are configuration, not hard-coded architectural constants.

## DetectedConflicts

```text
ConflictID | EventID | RelatedEventID | ColleagueID |
ConflictType | Severity | ReasonCode | ReasonText | SuggestedAction |
ConflictStatus | DetectedAt | LastCalculatedAt |
RuleID | RuleVersion | ResolvedAt | ResolvedBy |
Version | CreatedAt | CreatedBy | UpdatedAt | UpdatedBy | DeletedAt
```

Uniqueness must use a deterministic conflict fingerprint so recalculation updates the same logical warning rather than creating duplicates.

## OutreachLog

Append-only:

```text
OutreachID | EntityType | EntityID | Channel |
LaunchedAt | UserID | UserEmail | RequestID | ContextJSON
```

`OutreachLog` records an action launch only.

## IntakeRequests

```text
IntakeRequestID | SourceID | SourceResponseID | RequestType |
SubmitterName | SubmitterContact | ClientName |
EventTypeText | RequestedDate | RequestedTime | Location |
PreferredLanguage | Notes | RawPayloadJSON |
IntakeStatus | ReviewedBy | ReviewedAt |
PromotedEntityRefsJSON |
Version | CreatedAt | CreatedBy | UpdatedAt | UpdatedBy | DeletedAt
```

Unique active source constraint:

```text
SourceID + SourceResponseID
```

## SyncChanges

Append-only:

```text
ChangeSeq | AudienceKind | AudienceID | EntityType | EntityID |
Operation | RecordVersion | DetailVersion | PayloadJSON |
ChangedAt | RequestID
```

Only audience-authorized projections may be written to payload.

## ProcessedRequests

```text
RequestID | UserID | Action | EntityType | EntityID |
ResultStatus | ResultJSON | RequestFingerprint | ProcessedAt | ExpiresAt
```

## CalendarSyncQueue

```text
QueueID | EventID | Operation | Status | AttemptCount |
NextAttemptAt | LastAttemptAt | LastErrorCode | LastErrorMessage |
Version | CreatedAt | CreatedBy | UpdatedAt | UpdatedBy | DeletedAt
```

## AuditLog

Append-only:

```text
AuditID | Timestamp | UserID | UserEmail | Action |
EntityType | EntityID | PreviousValueJSON | NewValueJSON |
RequestID | Source
```

## Data conventions

- Booleans: `TRUE` / `FALSE`.
- Optional empty value: empty cell, never textual `null`.
- JSON: compact valid JSON.
- Timestamps: UTC ISO-8601 with `Z`.
- Calendar-only dates: `YYYY-MM-DD`.
- IDs: UUID.
- phone normalization: E.164 where possible.
- enums: uppercase snake case.
- no formulas in primary data columns.

## Protected/append-only sheets

At minimum:
- `SyncChanges`
- `ProcessedRequests`
- `OutreachLog`
- `AuditLog`

Panchangam rows are also protected from routine UI/manual editing; they are changed through the controlled import/reconciliation path.

## v1.1 → v1.2 migration

Codex must provide an explicit schema migration, not silently reinterpret old rows.

Minimum mapping:
- `Events.Status` → `Events.LifecycleStatus`.
- existing assignment `ACCEPTED` → `CONFIRMED`.
- existing assignment `DECLINED` → `UNAVAILABLE`.
- old task `EventID` → `RelatedEntityType=EVENT` + `RelatedEntityID=EventID`.
- initialize missing confirmation/readiness fields through a review-safe migration:
  - client confirmation: `UNKNOWN` unless evidence exists;
  - coverage/readiness: server recalculation;
  - generated occurrence provenance inferred only where EventSeries linkage is reliable.

## Schema verifier

Must:
1. create/validate exact worksheets and column order;
2. detect duplicate IDs;
3. validate foreign keys and enums;
4. validate append-only sheet protection;
5. validate series occurrence-key uniqueness;
6. validate `EventID + ColleagueID` active uniqueness;
7. validate conflict fingerprints;
8. validate Panchangam source coverage and duplicate dates;
9. detect malformed JSON fields;
10. validate active authorization, contact, queue, intake, idempotency, and
    system-state uniqueness constraints;
11. emit machine-readable report and non-zero exit on errors.

The active uniqueness checks include one Google subject per non-deleted user,
one normalized phone value and one primary contact per client/colleague,
one active Calendar queue row per event, one source response per intake source,
and unique request/change-sequence/system-state keys. Tombstoned rows are
excluded from these checks.
