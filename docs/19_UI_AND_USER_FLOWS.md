# UI and User Flows — v1.2

## 1. Design direction

The product is primarily used on a phone.

Visual style:
- calm;
- professional;
- trustworthy;
- blue as primary direction;
- compact rather than decorative;
- strong contrast;
- accessible status text/icons;
- restrained shadows and ornamentation.

## 2. Primary navigation

```text
Home | Today | This Week | Clients | More
```

This is normative for MVP mobile navigation.

## 3. Role-specific Home

### Lead/Admin — Command Center

```text
COMMAND CENTER
├── Smart Daily Brief
│   ├── Today count
│   ├── Next ceremony
│   └── freshness
├── Needs Attention
│   ├── confirmation
│   ├── readiness
│   ├── task
│   ├── operational risk
│   ├── series health
│   └── sync/Calendar issue
├── Next Up
└── Split Focus
    ├── Admin Insights
    └── Review Queue
```

Admin Insights are operational counts/trends derived from current data, not an advanced BI subsystem.

### Assistant — Assigned ceremony first

Assistant Home:
- today's assigned ceremonies;
- next assigned ceremony;
- required response;
- map/contact/lead actions;
- changes since last sync where useful.

No admin metrics.

## 4. Compact Field Mode

Today and This Week use compact rows.

Each row:

```text
TIME     Ceremony title                         [Dominant state]
         Client · locality · assignment summary
         Why: <attention reason when needed>

         [PRIMARY] [secondary] [secondary]
```

Rules:
- one primary action;
- max two secondary actions;
- dominant state badge only in list;
- full dimensions in detail;
- no decorative card content that pushes critical actions below the fold;
- touch targets remain mobile-friendly.

Primary-action examples:
- View
- Review
- Resolve
- Confirm
- Accept

Secondary examples:
- WhatsApp
- Call
- Map
- Follow up

## 5. Dominant-state selection

The list badge is presentation logic, not a replacement domain state.

Suggested priority:

```text
critical operational risk
    ↓
missing/unresolved coverage
    ↓
client follow-up
    ↓
blocking task/readiness risk
    ↓
ready
    ↓
lifecycle-only state
```

Detail screen always shows all relevant dimensions.

## 6. “Why this needs attention”

Every attention item shows:
- short reason;
- affected person/event;
- consequence or deadline where known;
- recommended next action.

Good:

> Narayan has not confirmed the 10:30 AM assignment. Follow up before 9:30 AM.

Bad:

> Pending.

Good:

> Series has no generated future occurrence after 12 Sep because Panchangam source coverage ends.

Bad:

> Series error.

## 7. Ceremony detail

Sections:

```text
Ceremony identity/time/location
Lifecycle
Readiness + reasons
Client confirmation
Assigned purohits + individual responses
Coverage summary
Operational risks
Preparation/follow-up tasks
Notes
Calendar/sync freshness
Communication Hub
```

## 8. Limited Communication Hub

Detail-level quick actions:
- WhatsApp
- Call
- Email
- Map
- Copy/share summary
- Create follow-up

Do not turn MVP into a messaging client.

If WhatsApp/call/email launch is logged, label it as:
> Outreach launched

not:
> Message sent

unless the app has independent evidence.

## 9. Clients

Lead/admin:
- search all authorized clients;
- compact list;
- upcoming/past ceremonies;
- last outreach launch;
- quick contact;
- create follow-up.

Assistant:
- only clients visible through current assignment authorization.

## 10. Filtered lists

Today/Week filters may include:
- All
- Needs attention
- Ready
- Pending confirmations
- Operational risks
- My assignments

Filters operate against local IndexedDB data.

## 11. Review Queue

Lead/admin review queue can contain:
- intake promotion;
- incomplete migrated record;
- assignment coverage;
- client follow-up;
- operational conflict;
- series reconciliation;
- series health;
- Calendar sync retry.

Review Queue entries link to the authoritative record/action.

## 12. Freshness UI

Show compact freshness state:
- `Synced just now`
- `2 changes waiting`
- `Offline`
- `Readiness calculated 4 min ago`
- `Series generated yesterday`
- `Panchangam source: 2026-v3`

Do not make manual “refresh everything” the normal workflow.

## 13. Create ceremony flow

Mobile progressive flow:
1. ceremony/event type;
2. client;
3. date/time/location;
4. recurrence if needed;
5. assignments/coverage;
6. review/create.

For a Panchangam series, the user selects recurrence intent and source-normalized value; they do not choose/infer astronomy.

## 14. Panchangam series UI

Example:

```text
Recurrence
● Monthly Amavasya

Generate through:
[ next 365 days ]

Source:
2026-v3 · verified through 31 Dec 2027

Preview
12 future occurrences
[Review Dates]
```

Tithi:

```text
Masa     [Shravana]
Paksha   [Krishna]
Tithi    [Ashtami]
```

Generated dates must be previewable.

## 15. Series Health UI

Healthy:
> ✓ Generated through 07 Aug 2027

Warning:
> ⚠ Source coverage ends 31 Dec 2026, before the desired horizon.

Error:
> ⛔ No future occurrence generated. Review series/source.

## 16. Operational conflict vs version conflict

Operational:
> ⚠ Suresh has another ceremony ending 30 minutes earlier.

Technical version conflict:
> This record changed on the server while you were editing. Review the latest version before saving.

Never use the same badge/dialog for both.

## 17. Empty/offline/error states

- cache empty + offline: explain that first sync is required;
- stale data: remain usable, show age;
- failed mutation: retain in outbox, show retry/review;
- source invalid: do not generate; show import error/review;
- no attention items: calm success state, not an empty alarming panel.

## 18. Accessibility
- status text not color-only;
- minimum comfortable touch targets;
- semantic buttons/labels;
- logical tab order;
- readable default text;
- avoid horizontally dense tables on mobile.

## 19. UX acceptance

A lead should be able to answer in under a few interactions:
- What do I have today?
- What needs attention and why?
- Who has not confirmed?
- Is this ceremony ready?
- Is there an assignment/time risk?
- What is the next action?
- Is recurrence/sync data fresh?

An assistant should be able to answer:
- What am I assigned to?
- What must I confirm?
- When/where?
- Who can I contact?
