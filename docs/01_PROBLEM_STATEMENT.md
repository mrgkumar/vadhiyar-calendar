# Problem Statement

Ceremony coordination currently spans memory, notebooks, contacts, WhatsApp, calendars and informal discussions. This fragments client context, ritual requirements, recurring observances, assignment responses, changes and follow-ups.

```text
Clients ↔ Ceremonies ↔ Assignments ↔ Tasks ↔ Communication ↔ Recurrence
```

The lead should quickly answer: what is happening today/this week, what needs attention and why, who has confirmed, whether a ceremony is ready, whether there is a time/coverage risk, what action comes next, whether recurrence generation is healthy, and whether sync is fresh.

An assistant should quickly answer: what am I assigned to, when/where, what role, what authorized context can I see, what must I confirm/clarify, and what materially changed.

Constraints: Android/mobile primary use; WhatsApp remains dominant; low operational cost; Google ecosystem acceptable; assistants should not need spreadsheet access; connectivity may be intermittent; Google API calls must be batched/cached/rate-controlled; Hindu-calendar recurrence must be supported without asking the app to invent astronomy.
