# Domain-Specific Requirements

## Compliance & Regulatory
- The product does not currently operate in a formally regulated domain such as healthcare, finance, or government, so MVP delivery does not depend on industry-specific certification or audit frameworks.
- Even so, the system will store personal contact information, addresses, ceremony details, and internal coordination notes, so it must follow sound privacy and access-control practices from the start.
- Role-aware access is required so users see and update only the information appropriate to their operational role.
- Data handling should remain intentionally simple in MVP, with minimal unnecessary retention of sensitive personal details.

## Technical Constraints
- Mobile-first usability is a hard constraint, not a preference, because the primary work happens on smartphones in the field.
- Data entry must remain lightweight and fast; if record creation or updating feels heavy, users will revert to WhatsApp, calls, and memory.
- The permission model must support shared visibility while staying simple enough for non-technical users to trust and understand.
- The product must fit within a Google-first no-code architecture, which means design choices should favor configuration, maintainability, and operational simplicity over custom complexity.
- The underlying schema must be durable enough to support future modules such as payment tracking, payout workflows, and reporting without requiring a major redesign.

## Integration Requirements
- Google Sheets is required as the structured data backbone for clients, colleagues, events, assignments, supporting records, and Panchangam reference data used for recurrence generation.
- AppSheet is required as the primary application layer for mobile and web interaction.
- Google Calendar is required for event scheduling, reminders, and visibility into generated upcoming ceremony occurrences.
- Google Forms is required for lightweight intake and update flows where full application access is unnecessary or undesirable.
- WhatsApp, phone, and email launch actions are required because the product is intentionally designed to strengthen existing communication behavior rather than replace it.

## Operational Domain Patterns
- The product should treat communication tools as companion channels and the app as the operational source of truth.
- Daily and weekly visibility are core operational patterns in this domain and must be surfaced prominently.
- Recurring observances in this domain may follow Panchangam logic rather than only Gregorian date repetition, so the product must support ritual scheduling based on Indian calendar constructs such as masa, paksha, tithi, and nakshatra.
- For MVP, Panchangam recurrence should rely on a maintained Google Sheet whose Gregorian-date rows contain the relevant lunar-calendar columns, including shraddha thithi, nakshatra, paksha, and related recurrence inputs needed by ceremonies in scope.
- The system should support both structured fields and flexible notes, because ritual coordination requires searchable data as well as free-text context.
- Multi-user coordination must stay understandable at a glance, especially around assignment status, responsibility, and upcoming work.

## Risk Mitigations
- Risk: Users continue coordinating only through WhatsApp and bypass the system.
  Mitigation: Make the system most valuable for planning, assignment visibility, and reusable context rather than trying to replace chat.
- Risk: Data entry friction causes incomplete records and weak adoption.
  Mitigation: Keep mandatory fields minimal and optimize every core workflow for quick mobile use.
- Risk: Multiple users edit records without clear boundaries, reducing trust in the system.
  Mitigation: Start with a simple role model and explicit editing responsibilities.
- Risk: The team adds payment, automation, or analytics features too early and weakens the MVP.
  Mitigation: Hold the MVP boundary around coordination and only expand once workflow fit is proven.
- Risk: Platform or licensing constraints in AppSheet affect rollout or long-term scale.
  Mitigation: Validate the workflow with a small pilot and confirm usage patterns before broader expansion.
