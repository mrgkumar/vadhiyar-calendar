# Functional Requirements

## Client & Contact Management

- FR1: Lead purohit can create client records with the essential details needed for ceremony coordination.
- FR2: Lead purohit can view and update client records.
- FR3: Lead purohit can store multiple contact numbers for a client.
- FR4: Lead purohit can record notes, preferences, and recurring context for a client.
- FR5: Lead purohit can search for and retrieve client records during active coordination.
- FR6: The system can associate each client with related past and upcoming ceremonies.
- FR6a: Lead purohit/admin can define configurable client-specific fields to capture additional client details needed by the practice over time.
- FR6b: The system can store and display values for admin-configured client-specific fields on client records.
- FR6b1: Admin-configured client-specific fields can use a controlled MVP field-type set consisting of text, number, date, boolean, and select.
- FR6b2: Admin-configured client-specific fields can support default values where appropriate for the selected field type.
- FR6b3: Admin-configured client-specific fields can be retired without deleting previously stored values.
- FR6c: The permission model can control whether configurable client-specific fields are visible or editable by assistants for assigned ceremonies.

## Colleague & Collaborator Management

- FR7: Lead purohit can create and update colleague or assistant records.
- FR8: Lead purohit can maintain active or inactive status for colleagues or assistants.
- FR9: Lead purohit can store contact details for colleagues or assistants needed for ceremony coordination.
- FR10: Lead purohit can view collaborator details relevant to assignment and communication.

## Ceremony & Event Management

- FR11: Lead purohit can create one-time ceremony records.
- FR12: Lead purohit can create recurring ceremony records using a Panchangam-aware recurrence model appropriate for MVP.
- FR13: Lead purohit can link a ceremony to an existing client record.
- FR14: Lead purohit can capture date, time, event type, lifecycle state, readiness state, client confirmation state, assistant confirmation state, location, and map link for a ceremony.
- FR15: Lead purohit can capture special requirements, instructions, and free-text notes for a ceremony.
- FR16: Lead purohit can update ceremony details when plans change.
- FR17: The system can maintain defined lifecycle states for ceremonies across their operational workflow.
- FR17a: The system can maintain a separate readiness state for ceremony records so operational lifecycle and data completeness are not conflated.
- FR17b: The system can track client confirmation status separately from ceremony lifecycle state and collaborator assignment status.
- FR17c: The system can track assistant confirmation status separately from ceremony lifecycle state, even when assignment workflow details are also captured per collaborator.
- FR18: Lead purohit can review past ceremony records for continuity and reference.
- FR18a: Lead purohit/admin can create and manage ceremony templates or presets for common ritual types.
- FR18b: The system can prefill ceremony details, notes, configurable client fields, follow-up suggestions, or recurrence defaults from a selected ceremony template where applicable.

## Assignment & Coordination

- FR19: Lead purohit can assign one or more collaborators to a ceremony.
- FR20: The system can track assignment role and assignment status for each collaborator on a ceremony.
- FR20a: The system can distinguish assistant confirmation from client confirmation so each can be reviewed and resolved independently.
- FR20b: The system can maintain a ceremony-level assistant confirmation state summarizing whether required assistant coverage for the ceremony is still pending, confirmed, needs follow-up, or unresolved.
- FR21: Assistant purohit can view ceremonies assigned to them.
- FR22: Assistant purohit can view the event details, notes, timing, and related context needed to fulfill an assigned ceremony.
- FR23: Assistant purohit can update their own assignment status.
- FR24: Lead purohit can review collaborator assignment states across upcoming ceremonies.
- FR25: Lead purohit can adjust collaborator assignments when ceremony plans change.

## Planning, Dashboard & Visibility

- FR26: Lead purohit can view a today-focused list of relevant ceremonies and coordination items.
- FR27: Lead purohit can view a this-week list of relevant ceremonies and coordination items.
- FR28: The system can highlight pending client confirmations, pending assistant confirmations, incomplete assignments, and follow-up needs.
- FR29: Lead purohit can identify unassigned or partially assigned ceremonies.
- FR30: Lead purohit and assistant purohit can open relevant client or ceremony records directly from planning and dashboard views.
- FR31: The system can present key coordination context in a form suitable for quick mobile review.
- FR31a: The system can highlight detected conflicts or scheduling risks in planning and ceremony views based on configurable conflict-detection rules.
- FR31f: The system can present a smart daily brief for the lead purohit summarizing today’s ceremonies, readiness, pending confirmations, follow-up items, and detected conflicts.
- FR31g: The system can calculate and display a ceremony readiness score or readiness status derived from confirmations, assignments, follow-up tasks, and required coordination details.
- FR31h: The system can provide admin insight views focused on operational risks, unresolved work, upcoming readiness gaps, and data-quality issues.

## Follow-Up Tasks & Operational Actions

- FR31b: Lead purohit/admin can create lightweight follow-up tasks linked to a client, ceremony, assignment, or intake record.
- FR31c: Follow-up tasks can store an owner, due date, status, and brief note.
- FR31c1: Follow-up tasks can use a controlled MVP status set consisting of Open, In Progress, Waiting, Done, and Cancelled.
- FR31d: The system can surface overdue and upcoming follow-up tasks in planning and dashboard views.
- FR31e: Material ceremony changes, unresolved confirmations, or intake review may create suggested follow-up tasks for admin review.
- FR31i: The system can suggest next actions after important workflow events such as ceremony creation, material updates, unresolved confirmations, intake conversion, or detected conflicts.

## Communication & Action Launching

- FR32: Lead purohit and assistant purohit can launch WhatsApp communication from relevant client, colleague, or ceremony records.
- FR32a: Launching WhatsApp/Call actions must automatically log a `last_outreach_at` timestamp and `last_outreach_by` email to the relevant ceremony, client, or collaborator record to maintain a coordination trail.
- FR33: Lead purohit and assistant purohit can launch phone calls from relevant records.
- FR34: Lead purohit and assistant purohit can launch email actions from relevant records.
- FR35: Lead purohit and assistant purohit can access communication actions without losing the operational context of the record they are viewing.
- FR36: Lead purohit and assistant purohit can copy or share event details manually when direct communication launch is insufficient.

## Reminders, Scheduling & Calendar Coordination

- FR37: Lead purohit can maintain ceremony schedules through calendar-linked coordination workflows.
- FR38: The system can support reminders for upcoming ceremonies and coordination needs.
- FR39: The system can reflect one-time and recurring ceremonies in planning and reminder workflows.
- FR40: Lead purohit and assistant purohit can rely on reminder-linked scheduling as part of the coordination workflow.
- FR40a: The system must enforce an 'Outward-Only' sync, where AppSheet/Sheets data overwrites manual Google Calendar changes to prevent calendar drift.

## Intake & Record Capture

- FR41: Intake-only contributors can submit new client or ceremony requests through a lightweight form-based flow that is part of MVP.
- FR42: The system can route submitted intake information into an intake queue or draft workflow for review before it becomes operationally active.
- FR43: Lead purohit, or a specifically chosen assistant acting in a delegated review role, can review, complete, link, convert, update, or reject intake-submitted records before using them operationally.

## Bootstrap, Migration & Initial Data Setup

- FR44: Lead purohit can bootstrap the system with existing client, collaborator, and upcoming ceremony information without needing to recreate everything from scratch manually inside the app.
- FR45: The system can support an initial import or structured bulk-entry workflow for core records needed to start MVP usage.
- FR46: Lead purohit can mark imported or newly entered records with a readiness state of incomplete so they remain usable while missing details are filled in later.
- FR47: The system can distinguish between draft, incomplete, active, inactive, and archived readiness states during the initial migration period so partially cleaned data does not pollute day-to-day coordination views.

## Roles, Permissions & Shared Usage

- FR48: The system can support role-aware access for lead purohit, assistant purohit, and intake-only contributor users.
- FR49: Lead purohit can view and manage all relevant operational records.
- FR50: Assistant purohit can be limited to viewing and updating only the parts of the workflow appropriate to their role.
- FR50a: Assistant users must retain visibility of assigned ceremonies for the full duration of the scheduled day, even after completion, to prevent data blackout during rituals.
- FR51: Intake-only contributors can submit information without receiving full access to operational records.
- FR52: The permission model must define, at minimum, whether each role can view, create, edit, or launch communication for clients, ceremonies, assignments, reminders, and intake records.
- FR53: Assistant purohits can view only the ceremony, assignment, client contact, location, and note details required to fulfill assigned work.
- FR54: The system can separate assistant-visible operational notes from admin-only internal notes when sensitive coordination context should not be broadly shared.
- FR55: Assistant purohits must not be able to view or edit unrelated ceremonies, other assistants' private contact details, or admin-only coordination notes unless explicitly required for an assigned ceremony.
- FR56: Lead purohit can manage app-user access records that map signed-in user identities to collaborator or intake-only roles.
- FR57: Lead purohit can assign, change, activate, deactivate, or revoke app access for a user without deleting the related collaborator history.
- FR58: The system can distinguish between a collaborator profile used for operational history and an app-user account used for sign-in and permissions.
- FR59: Lead purohit can review whether a user currently has app access, what role they have, and which collaborator profile they are linked to.
- FR60: The system should provide a simple admin workflow for resolving common access issues such as wrong role, inactive access, or missing collaborator linkage.

## Operational Integrity & Data Foundation

- FR61: The system can maintain a shared operational source of truth across clients, ceremonies, collaborators, assignments, reminders, follow-up tasks, intake records, recurrence rules, generated occurrences, and app-user access records.
- FR62: The system can support both structured fields and flexible notes within the same coordination workflow.
- FR63: The system can maintain the relationships between clients, ceremonies, collaborators, assignments, app-user accounts, and related records needed for operational continuity.
- FR64: The system can preserve core coordination data in a way that allows future operational modules to be added without disrupting existing workflows.
- FR64a: The system can support a controlled extension mechanism for client records through admin-configured fields without requiring redesign of the base client schema for each new detail type.
- FR65: Lead purohit can configure one global archival threshold in days for MVP operational data cleanup.
- FR66: The system can automatically or systematically move eligible completed or inactive operational records out of the default active working set once they exceed the configured archival threshold.
- FR67: Archived records must remain available for history, lookup, and reporting while being excluded from default operational views and sync-heavy working sets.

## Recurrence & Change Handling

- FR68: The system can support a clearly defined MVP recurrence model based on Panchangam-aware ritual scheduling rather than only simple Gregorian repetition.
- FR69: The system can store recurrence rules using the minimum required Indian calendar attributes for each supported observance pattern, including monthly Amavasya-style observances, monthly nakshatra-based observances, and yearly shraddha thithi observances tied to a lunar month and thithi.
- FR70: The system can generate future ceremony occurrences from stored recurrence rules using Panchangam reference data supplied through a maintained Google Sheet rather than by deriving the lunar calendar algorithmically inside the MVP.
- FR70a: The system can maintain generated recurring occurrences for the next 365 days, or for the period covered by available Panchangam sheet data when less than 365 days is available.
- FR71: Lead purohit can edit a single generated ceremony occurrence without unintentionally changing the source recurrence rule or the rest of the series.
- FR72: Lead purohit can edit a future recurrence rule when an ongoing observance pattern changes, while preserving history for already generated or completed occurrences.
- FR72a: The system can preserve the link between a recurrence rule and its generated occurrences so reminders, assignments, confirmations, and history remain understandable.
- FR72b: When a generated occurrence changes, the system can identify whether linked reminders, client confirmations, assistant assignments, and follow-up needs require re-confirmation.
- FR72c: The system must provide a 'Series Health' audit view that flags recurring ceremony series with no generated events in the upcoming horizon to prevent logic failures.

## Validation, Measurement & Pilot Evidence

- FR73: The system can capture the minimum evidence needed to evaluate MVP adoption, including ceremony creation/update activity, client confirmation activity, assignment response activity, intake conversion activity, follow-up completion activity, and planning-view usage.
- FR74: The system can identify records that are incomplete against MVP-required coordination fields so data quality can be reviewed during the pilot.
- FR74a: The system must detect and flag 'orphaned' records (missing parent IDs), 'Identity-Profile' mismatches, or other data integrity failures in an admin-facing audit view.
- FR75: The system can record key operational state changes such as assignment acceptance, reassignment, major ceremony updates, and access-status changes with timestamps sufficient for pilot review.
- FR76: Lead purohit can review simple pilot-health indicators such as upcoming ceremonies missing required context, pending client confirmations, pending assistant confirmations, unresolved follow-up items, and users with inactive or mismatched access.
- FR77: The pilot review process must define a consistent review cadence, at minimum weekly during active MVP validation.
- FR77a: The system can record detected conflict events and whether they were reviewed or resolved during pilot operations.
- FR77b: The system can record readiness-state changes, suggested-next-action usage, and daily-brief or admin-insight usage sufficient for pilot evaluation.
- FR77c: The system must display a 'Last Sync' timestamp on the Home screen and label script-generated data (e.g., Conflicts, Reminders) with 'Last Calculated' timestamps.
