# Implementation Clarifications

## Data Ownership & Source of Truth

The MVP must define ownership for each operational object so users and builders do not treat every integrated tool as equally authoritative.

- AppSheet is the primary operational interface where users view, create, and update records.
- Google Sheets is the canonical data store for structured records including clients, collaborators, ceremonies, assignments, intake records, recurrence rules, generated occurrences, and reference data, including the Panchangam sheet used for recurrence generation.
- Google Calendar is the scheduling and reminder channel derived from approved ceremony occurrences rather than a parallel manual system of record.
- Google Forms is a controlled intake channel for creating intake or draft records that require review before becoming operationally active.
- WhatsApp, phone, and email remain external communication channels and are never treated as canonical record stores.

If integration sync is delayed or fails, the last successfully saved operational record in AppSheet and Google Sheets should be treated as the authoritative state. Calendar or form artifacts that have not yet synchronized must be shown as pending or stale rather than assumed correct.

## Client Configurable Fields

Client records should support a controlled set of admin-configured fields so the practice can begin capturing additional client-specific details over time without restructuring the base data model for each new requirement.

- Lead purohit/admin should be able to define additional client fields with a field label, a controlled MVP field type, and active or inactive status.
- Supported configurable client field types for MVP should be limited to text, number, date, boolean, and select.
- Select fields should support a defined option list managed by the lead purohit/admin.
- Configurable client fields should support default values where appropriate for the chosen field type.
- Configurable client fields should supplement, not replace, the core client fields required for MVP coordination.
- Configurable client fields should not be required in MVP and should not support arbitrary reordering as part of the initial implementation.
- Retiring a configurable client field should prevent further operational use while preserving previously captured values for historical reference.
- The system should preserve a stable client record experience on mobile even as configurable fields are added, so these fields should remain optional unless explicitly promoted into the required workflow later.
- Visibility and edit access for configurable client fields should remain role-aware, especially where future client-specific details may be sensitive or irrelevant to assistants.

## Ceremony Templates

Ceremony templates should reduce repetitive data entry for commonly performed ritual types while preserving flexibility for ceremony-specific edits.

- Lead purohit/admin should be able to define templates or presets for common ceremony types.
- A template may provide default notes, default special requirements, suggested follow-up tasks, recurrence defaults, and recommended configurable client fields where relevant.
- Applying a template should prefill the ceremony draft but should not prevent later editing of the resulting ceremony record.
- Templates should remain optional and should support faster creation rather than introducing a rigid workflow.

## Intake Workflow Definition

For this product, intake means lightweight capture of a new ceremony request, new client request, or update request before it is reviewed and converted into the main operational workflow.

- Intake is explicitly part of MVP, not a post-MVP enhancement.
- Intake submissions should enter a reviewable intake queue or draft state rather than becoming immediately trusted operational records.
- A lead purohit/admin, or a specifically chosen assistant delegated for intake review, should be able to review intake, complete missing fields, match it to an existing client, create a new client where needed, and convert the request into a live ceremony or follow-up action.
- Intake should collect only the minimum information required to start coordination, such as requester name, family or client name, phone number, requested ceremony type, preferred date or timing, location, and free-text notes.
- Intake records should preserve source context so the lead purohit can see what was originally submitted even after operational cleanup.
- Intake review responsibility should remain explicit so only approved reviewers can update intake records or convert them into operational records.

## Follow-Up Tasks

The product should support lightweight follow-up tasks as part of the operational workflow so unresolved coordination work does not remain hidden inside notes, memory, or chat.

- Follow-up tasks should be linkable to a client, ceremony, assignment, or intake record.
- A follow-up task should include a title or short note, an owner, a due date where relevant, and a simple status.
- Follow-up task statuses for MVP should be limited to Open, In Progress, Waiting, Done, and Cancelled.
- Follow-up tasks should appear in dashboard and planning views when they are due soon, overdue, or blocking coordination.
- The system may suggest follow-up tasks when important situations occur, such as pending confirmations, intake needing review, or ceremony details changing materially, but the lead purohit/admin should retain control over whether suggested tasks become active.

## Ceremony Readiness

Ceremony readiness should give the lead purohit a fast operational signal about whether a ceremony is actually prepared for execution, not just whether a record exists.

- Ceremony readiness should be derived from the current state of required coordination details, client confirmation, assistant confirmation, follow-up tasks, and other required ceremony context defined for MVP.
- MVP readiness output may be implemented as a simple status or score, but it should remain interpretable at a glance in mobile views.
- Readiness should support the smart daily brief, admin insight views, and ceremony-level review screens.

## Smart Daily Brief

The smart daily brief should act as a phone-first operational summary for the lead purohit at the start of the day or during active coordination.

- The daily brief should summarize today’s ceremonies, readiness gaps, pending confirmations, overdue or upcoming follow-up tasks, and detected conflicts.
- The daily brief should prioritize exceptions and risks over generic volume counts.
- The daily brief should let the user jump directly into the affected ceremony, task, or client record.

## Admin Insights

Admin insights should surface operational problems that require management attention rather than generic business analytics.

- Admin insight views should highlight upcoming ceremonies missing required context, pending confirmations, unresolved follow-up work, readiness risks, inactive or mismatched access, and detected conflicts that still need review.
- Admin insights should help the lead purohit review system trustworthiness and operational hygiene on a weekly basis.
- MVP admin insights should stay simple, action-oriented, and directly traceable back to underlying records.

## Suggested Next Actions

Suggested next actions should help the system feel proactive by recommending likely operational steps when important workflow events occur.

- The system may suggest next actions after ceremony creation, material updates, unresolved confirmations, intake conversion, or detected conflicts.
- Suggested next actions may include follow-up creation, reminder review, confirmation follow-up, reassignment review, or record-completion prompts.
- Suggested next actions should remain recommendations for admin review rather than irreversible automatic changes in MVP.

## Conflict Detection Rules

Conflict detection should help the lead purohit identify scheduling and staffing risks without forcing one rigid interpretation of what counts as a conflict.

- Conflict-detection rules should be configurable by the lead purohit/admin.
- MVP conflict rules may include overlapping ceremonies for the same collaborator, overlapping ceremonies for the lead purohit, missing required assistant coverage, or other operationally meaningful timing clashes.
- Conflict rules for overlapping ceremonies should support a configurable overlap threshold so adjacent events on busy days are allowed when the configured threshold is not exceeded.
- Conflict rules should support activation or deactivation so the practice can tune the system to its actual working style.
- Detected conflicts should appear as warnings or review items in planning and ceremony views rather than silently blocking normal editing.
- Where feasible in MVP, detected conflicts should also provide simple resolution suggestions such as reviewing reassignment, tolerating the overlap under the configured threshold, or checking whether a follow-up decision is still pending.

## MVP Access Matrix

The MVP permission model should be implemented using a simple, explicit access matrix:

- Lead purohit/admin: full view and edit access across clients, ceremonies, assignments, reminders, and intake review.
- Assistant purohit: view assigned ceremonies, assignment status, required client contact details, location, relevant ceremony notes, and communication launch actions; update only their own assignment status and any narrowly allowed response notes, unless explicitly delegated as an intake reviewer.
- Intake-only contributor: submit intake through forms only; no direct access to operational records after submission unless explicitly upgraded to another role.

For MVP, "required client contact details" should mean only the minimum contact information needed to coordinate the assigned ceremony, not the client's full history or unrelated family records.

Where sensitive notes exist, the PRD should assume two note classes for MVP:

- shared operational notes visible to the people executing the ceremony
- internal admin notes visible only to the lead purohit/admin

The MVP should also assume a small admin-only access-management workflow:

- a signed-in app user is identified by login email
- the app user record maps that email to a product role
- where relevant, the app user record links to a collaborator profile
- access can be deactivated without deleting collaborator or assignment history

### Role-by-Entity Permission Matrix

| Entity / Action | Lead Purohit / Admin | Assistant Purohit | Intake-Only Contributor |
| --- | --- | --- | --- |
| App Users / Access - View | Yes | No | No |
| App Users / Access - Create | Yes | No | No |
| App Users / Access - Edit Role / Activate / Deactivate | Yes | No | No |
| Clients - View | Yes, all client records | Only for clients tied to assigned ceremonies and only required coordination details | No |
| Clients - Create | Yes | No | No |
| Clients - Edit | Yes | No | No |
| Clients - Launch communication | Yes | Yes, only for clients tied to assigned ceremonies | No |
| Ceremonies - View | Yes, all ceremonies | Only assigned ceremonies | No |
| Ceremonies - Create | Yes | No | No |
| Ceremonies - Edit | Yes | No | No |
| Ceremonies - Change status | Yes | No, except own assignment response where exposed through assignment flow | No |
| Assignments - View | Yes, all assignments | Only own assignments | No |
| Assignments - Create / Reassign | Yes | No | No |
| Assignments - Update status | Yes | Yes, own assignment only | No |
| Collaborators - View | Yes, all collaborator records | Only collaborator details necessary for shared assigned ceremonies | No |
| Collaborators - Create / Edit | Yes | No | No |
| Reminders / Calendar links - View | Yes | Yes, for assigned ceremonies | No |
| Reminders / Calendar links - Manage | Yes | No | No |
| Shared operational notes - View | Yes | Yes, for assigned ceremonies | No |
| Shared operational notes - Edit | Yes | No | No |
| Internal admin notes - View / Edit | Yes | No | No |
| Intake submissions - Create | Yes, where needed | No | Yes |
| Intake submissions - Review / Approve | Yes | Only if explicitly delegated for intake review | No |

Implementation rule: if a permission is not explicitly granted in this matrix, it should be treated as not allowed in MVP.

Implementation note: collaborator records and app-user access records should not be treated as the same entity. A collaborator may exist historically without active app access, and access may be revoked without deleting operational history.

## Operational Archival Strategy

To keep the MVP operationally fast and understandable on mobile, the system should separate default working data from historical data through a simple archival policy.

- MVP should use one global archival threshold configured in days by the lead purohit/admin.
- Eligible completed or inactive records should move out of the default active operational dataset after they exceed that threshold.
- Archived records should remain available for history, lookup, and reporting, but should not appear in default dashboard, planning, or assignment working views unless explicitly requested.
- The archival policy should reduce sync-heavy active datasets and support continued usability as records accumulate over time.

For MVP, this global archival threshold should apply consistently rather than introducing separate thresholds per record type.

## Bootstrap & Migration Strategy

The MVP should support a realistic first-use path for an existing practice, not just greenfield data entry.

- Initial setup should allow import or structured entry of current clients, active collaborators, and the upcoming ceremony pipeline.
- Historical records may be imported selectively, with priority given to upcoming ceremonies and high-value recurring families rather than exhaustive backfill.
- Records imported with incomplete details should remain usable if clearly marked for later cleanup.
- Dashboards should prioritize active and upcoming records so partially migrated legacy data does not degrade trust.

For MVP, migration should prioritize the next 30 to 90 days of upcoming work and the minimum client history needed to execute those ceremonies reliably.

## Recurrence Model Definition

To keep MVP scope controlled, recurrence should start with a constrained model:

- support one-time ceremonies plus recurring observances defined through Panchangam-aware rules in the core MVP data model
- use a maintained Panchangam Google Sheet as the authoritative recurrence reference for MVP, with Gregorian-date rows containing the lunar-calendar columns required by ceremonies in scope
- support the minimum validated ritual recurrence patterns required for the pilot, including monthly Amavasya-style observances, monthly nakshatra-based observances, and yearly shraddha thithi observances tied to a lunar month and thithi
- match recurrence rules against the Panchangam sheet data instead of assuming fixed Gregorian monthly or annual repetition
- maintain generated occurrences for the next 365 days, or for the period covered by available Panchangam sheet data when less than 365 days is available
- treat ad hoc follow-up dates as manually created future ceremonies rather than true recurrence rules
- allow one-off exceptions for a single generated occurrence
- keep source-rule edits separate from single-occurrence edits
- ensure changed occurrences trigger review of reminders, client confirmations, and assistant assignments tied to that occurrence

Anything beyond the validated pilot rule set, such as full generalized Panchangam automation for every possible observance pattern, unlimited long-range schedule generation beyond the rolling generation window, or advanced astronomical customization beyond the supplied Panchangam sheet, should remain post-MVP unless pilot evidence proves it is essential.

For MVP, recurrence should be implemented as stored recurrence rules plus generated ceremony occurrences rather than as rules-only records shown directly in daily operations. Users should plan and edit the generated occurrences, while the source rule remains separately identifiable for future regeneration and maintenance.

## Pilot Measurement Plan

Because MVP success is primarily workflow validation, the product must produce enough evidence to judge adoption and reliability.

- Track whether upcoming ceremonies are being created and maintained in the system.
- Track whether assistants acknowledge or update assignments through the system.
- Track whether client confirmations are captured and resolved through the system rather than only in chat or memory.
- Track whether intake submissions are reviewed and converted into usable operational records.
- Track whether planning views are used regularly as part of day and week review.
- Track incomplete or stale records that could lead to missed coordination.
- Review these indicators at defined pilot checkpoints rather than relying on anecdotal impressions alone.

For clarity during MVP validation, the pilot review should use a small fixed scorecard reviewed weekly by the lead purohit/admin.

## Shared State Vocabulary

The MVP should use a small, stable set of states so dashboards, filters, and user actions remain predictable across roles. Lifecycle state and readiness state should be implemented as separate fields rather than one overloaded status vocabulary across all entities.

### Ceremony Lifecycle States

| State | Meaning | Who Can Set It | Notes |
| --- | --- | --- | --- |
| Draft | Ceremony record exists but is not yet ready for operational use | Lead purohit / admin | Used for intake review, incomplete migration, or partial creation |
| Scheduled | Ceremony is planned and active in the system | Lead purohit / admin | Default active state once minimum required details are present |
| Pending Confirmation | Ceremony is scheduled but still waiting on client confirmation, assistant confirmation, or another defined follow-up action | Lead purohit / admin | Should surface in pending views, but underlying confirmation fields should identify what is pending |
| Changed | Ceremony details were updated and related people may need re-confirmation | Lead purohit / admin | Temporary attention state after material change |
| Completed | Ceremony has been fulfilled | Lead purohit / admin | Historical reference remains visible where appropriate |
| Cancelled | Ceremony will not occur as planned | Lead purohit / admin | Must remain historically visible but excluded from active planning |
| Archived | Ceremony is no longer operationally active and is retained only for record/history | Lead purohit / admin | Used for cleanup and long-term history management |

Ceremony lifecycle state answers where an operational ceremony stands in its business workflow. It should not be reused to represent data completeness or migration cleanup.

### Client Confirmation States

Client confirmation should not be inferred only from ceremony lifecycle state. It should be stored explicitly so pending work can be understood without ambiguity.

| State | Meaning | Who Can Set It | Notes |
| --- | --- | --- | --- |
| Unknown | No confirmation attempt or outcome has been recorded yet | Lead purohit / admin | Default only when no outreach has happened |
| Pending | Client confirmation is still being awaited | Lead purohit / admin | Should surface in follow-up views |
| Confirmed | Client has confirmed the ceremony details | Lead purohit / admin | May require refresh if ceremony details change materially |
| Needs Follow-Up | Client interaction happened but details remain unresolved | Lead purohit / admin | Should remain visible until resolved |
| Cancelled by Client | Client cancelled or withdrew the ceremony request | Lead purohit / admin | Should normally drive ceremony cancellation or review |

### Assistant Confirmation States

Assistant confirmation should also be stored explicitly at the ceremony level so the lead purohit can quickly see whether required assistant coverage is secured, even though collaborator-level assignment states continue to provide detailed per-person workflow history.

| State | Meaning | Who Can Set It | Notes |
| --- | --- | --- | --- |
| Coverage Confirmed | Active assignment coverage is in place for the ceremony | Lead purohit / admin | Derived from assignment outcomes rather than edited assistant-by-assistant here |
| Waiting For One Assistant | Exactly one active assignment is still pending and no active assignment is at risk | Lead purohit / admin | Should surface in planning and follow-up views as a narrow waiting case |
| Coverage Risk | One or more active assignments need clarification or are unavailable | Lead purohit / admin | Should trigger reassignment, clarification, or escalation |
| Unresolved | The ceremony does not yet have a trusted coverage conclusion | Lead purohit / admin | Use when no active assignments exist, when assignment states are mixed, or after a material change invalidates the prior staffing conclusion |

Implementation rule:

- derive ceremony-level assistant confirmation only from active assignment rows
- if all active assignment rows are `Confirmed` or `Completed`, set ceremony-level assistant confirmation to `Coverage Confirmed`
- if exactly one active assignment row is `Pending` and no active assignment row is `Needs Clarification` or `Unavailable`, set it to `Waiting For One Assistant`
- if any active assignment row is `Needs Clarification` or `Unavailable`, set it to `Coverage Risk`
- if no active assignment rows exist or the active rows are in any other mixed state, set it to `Unresolved`

### Assignment States

| State | Meaning | Who Can Set It | Notes |
| --- | --- | --- | --- |
| Pending | Assignment created but assistant has not yet responded | Lead purohit / admin | Default initial assignment state |
| Confirmed | Assistant has confirmed they can fulfill the assignment | Assistant or lead purohit / admin | Visible in ceremony and dashboard views |
| Needs Clarification | Assistant needs more information before confirming | Assistant | Should surface as a follow-up item |
| Unavailable | Assistant cannot fulfill the assignment | Assistant or lead purohit / admin | Should trigger reassignment flow |
| Completed | Assistant fulfilled their role for the ceremony | Lead purohit / admin | Usually follows ceremony completion or same-day closeout |

### Migration / Record Readiness States

| State | Meaning | Who Can Set It | Notes |
| --- | --- | --- | --- |
| Draft | Record exists but is not ready for normal operational use | Lead purohit / admin | Common during import or intake review |
| Incomplete | Record may be used operationally but still needs cleanup or missing details | Lead purohit / admin | Should be visible in admin quality-review views |
| Active | Record is usable in normal workflows | Lead purohit / admin | Default steady-state for current clients, collaborators, and ceremonies |
| Inactive | Record is retained but not expected in current day-to-day operations | Lead purohit / admin | Useful for collaborators or clients not currently active |
| Archived | Record is preserved for history only and excluded from active workflows | Lead purohit / admin | Final low-visibility state |

Record readiness state answers whether a record is complete and trustworthy enough for day-to-day use. It should be applicable across clients, collaborators, ceremonies, and other operational records where data quality matters.

Implementation rule: dashboard filters, badges, and summary counts should use these exact state labels unless a later PRD revision changes them deliberately. Lifecycle state, readiness state, client confirmation state, and assignment state should remain distinct fields even when they are shown together in the UI.

## Sync Transparency

To ensure operational trust, the app must display the 'Last Sync' time on the Home screen. Script-generated data, such as Detected Conflicts and Calendar Reminders, must be clearly labeled with the timestamp when they were last calculated by the Apps Script to prevent users from acting on stale automated data.

## Visibility Grace Period

To prevent the 'Assistant Data Blackout' identified in the premortem, security filters must be configured to allow assistant visibility into assigned ceremonies for the full duration of the scheduled date. This ensures that even if a ceremony is marked as 'Completed' or 'Cancelled' during the day, the assistant still has access to the client notes, contact details, and map links until the day ends.

## Outward-Only Sync Enforcement

To prevent 'Calendar Drift', AppSheet/Google Sheets remains the sole canonical source of truth for ceremony data. The Apps Script integration must enforce an 'Outward-Only' sync policy, where manual changes made directly in Google Calendar are systematically overwritten by the data in the spreadsheet during the next synchronization cycle.

## Automatic Outreach Logging

Quick communication actions for WhatsApp and Phone will be implemented as AppSheet Grouped Actions. Every time a user clicks a communication link, the system will automatically:
1.  Launch the external communication app (WhatsApp or Phone dialer).
2.  Log a `last_outreach_at` timestamp and the `last_outreach_by` email to the relevant record.
This ensures that the coordination trail is preserved even when communication happens outside the app.
