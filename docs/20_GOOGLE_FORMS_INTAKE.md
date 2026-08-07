# Google Forms Intake

## Boundary

```mermaid
flowchart LR
    F[Google Form] --> R[(Raw response Sheet)]
    R --> I[Backend importer]
    I --> Q[(IntakeRequests)]
    Q --> REV[Admin review]
    REV -->|Promote| CORE[Clients / Events / Tasks]
    REV -->|Reject| CLOSED[Rejected]
```

Raw Form rows never become core records automatically.

Request types: NEW_CLIENT / NEW_EVENT / UPDATE_REQUEST.

Common fields: request type, submitter name/contact, client/family name, language, notes. Event fields: ceremony type, preferred date/time, location, requirements.

Each source has stable SourceID, response spreadsheet/worksheet, expected header mapping, last imported marker and active state, stored in backend/protected configuration.

Import: batch read new rows; derive SourceResponseID; dedupe SourceID+SourceResponseID; store compact raw JSON; map known fields without core writes; append IntakeRequests; admin sync/audit evidence; advance source marker only after successful import.

Promotion may match/create Client, create ClientImportantDate/Event/Task or record requested correction. It requires ADMIN session, idempotency, validation, duplicate-client warning, explicit mapped-field confirmation, audit and sync changes.

Pilot trigger order: protected admin manual import; later Cloud Scheduler; optional Apps Script form-submit notification may trigger import but never perform core mutation directly.

Privacy: collect minimum data, restrict form where practical, publish notice, validate lengths/formats, rate-limit import/promotion, treat notes/links as untrusted, define retention for raw/rejected submissions.
