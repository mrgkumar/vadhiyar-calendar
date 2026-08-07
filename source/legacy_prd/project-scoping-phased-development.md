# Project Scoping & Phased Development

## MVP Strategy & Philosophy

**MVP Approach:** Problem-solving MVP focused on validating that a shared, mobile-first coordination layer can reliably support real ceremony operations and replace fragmented memory, notebooks, and chat-driven planning.

**Validation Strategy:** The MVP should be built to answer one core question: will a lead purohit and collaborators actually use a structured shared system as part of their regular operating rhythm? Every MVP decision should support that learning goal before supporting broader optimization, reporting, or financial workflows.

The MVP is successful if it proves workflow fit, not feature completeness. It should deliver enough value that users prefer it for coordination, while staying narrow enough to be implemented, adopted, and validated quickly.

## MVP Feature Set (Phase 1)

**Core User Journeys Supported:**
- Lead purohit reviews today’s and this week’s work from a phone
- Lead purohit creates and updates ceremony records with relevant client context
- Lead purohit assigns collaborators and manages event changes
- Assistant purohit reviews assigned ceremonies and updates status
- Users launch WhatsApp, call, or email actions directly from relevant records

**Must-Have Capabilities:**
- Client records with only the essential notes and contact details needed for coordination
- Admin-configured client-specific fields for storing future detail categories without redesigning the client model
- Colleague / assistant records with active status and contact details
- One-time ceremony records and a Panchangam-aware recurring ceremony model suitable for MVP validation
- Ceremony lifecycle, readiness, client confirmation, assistant confirmation, notes, special requirements, location/map links, and lightweight linked follow-up actions
- Collaborator assignment with role and status tracking
- Today view and this-week view as the primary coordination surfaces
- A smart daily brief summarizing today’s priorities, readiness, conflicts, and follow-up needs
- Calendar-backed reminders
- One-tap communication launch actions
- Simple role-aware permissions for lead, assistant, and intake-only users
- Lightweight intake through forms as an explicit MVP workflow
- Ceremony templates or presets for common ritual types
- Configurable conflict-detection rules for overlapping ceremonies, collaborator clashes, and related operational risks
- Ceremony readiness scoring
- Auto-suggested next actions after important workflow events
- Admin insights focused on operational risk, pending work, and data quality
- Conflict resolution suggestions where configurable conflict rules detect issues

**Phase 1 Boundary Notes:**
- Lightweight intake through forms is part of MVP because request capture is one of the operational failure points the product is meant to fix.
- Admin maintenance capabilities should exist only to the extent required to keep records usable and the coordination workflow trustworthy.
- Record creation and editing flows should be intentionally short, with minimal mandatory fields, to protect mobile usability and adoption.
- Panchangam-based recurring ceremony support should focus on the minimum validated observance rules needed for the pilot and avoid overgeneralizing beyond ceremonies actually in scope.

## Post-MVP Features

**Phase 2 (Post-MVP):**
- Reusable checklists
- Improved intake and follow-up workflows
- Better assignment response flows
- Communication logging
- Richer dashboards and operational summaries

**Phase 3 (Expansion):**
- Payment tracking
- Assistant payout tracking
- Reports and analytics
- Deeper automations
- Broader operational workflow support if MVP adoption and data quality justify expansion

## Risk Mitigation Strategy

**Technical Risks:** The primary technical risk is introducing too much complexity into the no-code architecture before workflow fit is proven. Mitigation: constrain MVP to coordination-first capabilities, keep the Panchangam rule set intentionally narrow in the pilot, and defer broader recurrence generalization unless pilot usage clearly demands it.

**Market Risks:** The biggest market risk is that users continue coordinating mainly through WhatsApp and never adopt the system as a true operational tool. Mitigation: make the MVP strongest at schedule visibility, assignment clarity, reusable context, and communication launch speed.

**Resource Risks:** The biggest resource risk is trying to ship too many supporting workflows before the core loop is validated. Mitigation: prioritize the minimum feature set that supports real ceremony coordination, validate through a focused pilot, and expand only after real usage confirms the product’s value.
