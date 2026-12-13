import { describe, expect, it, vi } from "vitest";
import { ApiError, HttpSyncTransport } from "./sync";

const id = "00000000-0000-4000-8000-000000000001";

describe("HttpSyncTransport", () => {
  it("validates and maps backend bootstrap and delta payloads", async () => {
    const fetcher = vi.fn<typeof fetch>()
      .mockResolvedValueOnce(new Response(JSON.stringify({ environment: "local", dataset_generation: "fixture-1", cursor: 2, records: { Events: [{ EventID: id, EventTypeID: "fictional-event-type", Title: "Fictional ceremony", StartDateTimeUTC: "2026-08-08T10:00:00+00:00", EndDateTimeUTC: "2026-08-08T11:00:00+00:00", Timezone: "Asia/Kolkata", ClientID: "fictional-client", Location: "Fictional locality", LocationPending: "FALSE", MapsURL: "https://maps.example.test/fictional", Requirements: "Fictional requirements.", AssistantVisibleNotes: "Fictional visible note.", InternalNotes: "Fictional internal note.", CalendarProjectionRequired: "TRUE", LifecycleStatus: "CONFIRMED", ReadinessStatus: "READY", Version: 1 }] } })))
      .mockResolvedValueOnce(new Response(JSON.stringify({ cursor: 2, next_cursor: 3, dataset_generation: "fixture-1", has_more: false, changes: [{ entity_type: "Events", entity_id: id, operation: "UPSERT", payload: { EventID: id, Title: "Fictional ceremony", StartDateTimeUTC: "2026-08-08T10:00:00+00:00", ClientID: "fictional-client", Location: "Fictional locality", LifecycleStatus: "CONFIRMED", ReadinessStatus: "READY", Version: 2 }, record_version: 2, detail_version: 2 }] })));
    const transport = new HttpSyncTransport("https://api.example.test", fetcher);
    const bootstrap = await transport.fetchBootstrap();
    expect(bootstrap.records.events?.[0]).toMatchObject({ id, title: "Fictional ceremony", eventTypeId: "fictional-event-type", endDateTimeUtc: "2026-08-08T11:00:00+00:00", timezone: "Asia/Kolkata", locationPending: false, mapsUrl: "https://maps.example.test/fictional", requirements: "Fictional requirements.", assistantVisibleNotes: "Fictional visible note.", internalNotes: "Fictional internal note.", calendarProjectionRequired: true, readinessStatus: "READY", readinessReasons: [] });
    const delta = await transport.fetchDelta(2, 200);
    expect(delta.cursor).toBe(3);
    expect(delta.changes[0].entityType).toBe("events");
  });

  it("surfaces HTTP failures without treating them as successful sync", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response("", { status: 503 }));
    await expect(new HttpSyncTransport("https://api.example.test", fetcher).fetchBootstrap()).rejects.toEqual(expect.any(ApiError));
    await expect(new HttpSyncTransport("https://api.example.test", fetcher).fetchBootstrap()).rejects.toMatchObject({ status: 503 });
  });

  it("maps authorized client and contact rows into cache-safe records", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      environment: "production", dataset_generation: "generation-7", cursor: 7,
      records: {
        Clients: [{ ClientID: id, DisplayName: "Fictional Family", Locality: "Whitefield", City: "Bengaluru", AddressLine: "Fictional address", MapsURL: "https://maps.example.test/fictional", PreferredLanguage: "Kannada", PreferredContactMethod: "WHATSAPP", PostalCode: "560001", GeneralNotes: "Fictional note", PanchangamRitualProfileJSON: '{"familyTradition":"TAMIL","requiresLineageDetails":false}', RecordState: "ACTIVE", Version: 3 }],
        ClientContacts: [{ ClientContactID: "00000000-0000-4000-8000-000000000002", ClientID: id, ContactType: "PHONE", ContactValue: "+91 90000 00001", IsPrimary: "TRUE", WhatsAppEnabled: "FALSE", Version: 1 }],
      },
    })));
    const payload = await new HttpSyncTransport("https://api.example.test", fetcher).fetchBootstrap();
    expect(payload.records.clients?.[0]).toMatchObject({ id, displayName: "Fictional Family", locality: "Whitefield", city: "Bengaluru", addressLine: "Fictional address", mapsUrl: "https://maps.example.test/fictional", preferredLanguage: "Kannada", preferredContactMethod: "WHATSAPP", postalCode: "560001", generalNotes: "Fictional note", panchangamRitualProfile: { familyTradition: "TAMIL", requiresLineageDetails: false }, version: 3 });
    expect(payload.records.clientDetails?.[0]).toMatchObject({ clientId: id, contactType: "PHONE", isPrimary: true, whatsAppEnabled: false });
  });

  it("maps Gregorian client important dates into the cache shape", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      environment: "production", dataset_generation: "generation-dates", cursor: 6,
      records: { ClientImportantDates: [{ ClientImportantDateID: id, ClientID: "00000000-0000-4000-8000-000000000002", Label: "Fictional anniversary", DateMode: "GREGORIAN_ANNUAL", GregorianMonth: 8, GregorianDay: 15, Notes: "Fictional note", RecordState: "ACTIVE", Version: 2 }] },
    })));
    const payload = await new HttpSyncTransport("https://api.example.test", fetcher).fetchBootstrap();
    expect(payload.records.clientImportantDates?.[0]).toMatchObject({ id, clientId: "00000000-0000-4000-8000-000000000002", label: "Fictional anniversary", dateMode: "GREGORIAN_ANNUAL", gregorianMonth: 8, gregorianDay: 15, version: 2 });
  });

  it("maps curated Panchangam source rows without calculating dates", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      environment: "production", dataset_generation: "generation-panchangam", cursor: 12,
      records: { PanchangamDates: [{ PanchangamDateID: id, GregorianDate: "2026-08-15", Timezone: "Asia/Kolkata", PanchangamProfileID: "fictional-thanjavur-vakya", CalendarTradition: "VAKYA", Vara: "SATURDAY", Masa: "SHRAVANA", Paksha: "KRISHNA", Tithi: "ASHTAMI", TithiStartLocal: "2026-08-14T20:00:00+05:30", TithiEndLocal: "2026-08-15T20:00:00+05:30", Nakshatra: "ROHINI", NakshatraStartLocal: "2026-08-15T01:00:00+05:30", NakshatraEndLocal: "2026-08-15T13:00:00+05:30", Yoga: "FICTIONAL_YOGA", Karana: "FICTIONAL_KARANA", IsAmavasya: "FALSE", SourceLabel: "Fictional curated source", SourceVersion: "2026-v1", SourceRevision: "fictional-revision", SunriseLocal: "06:02", SunsetLocal: "18:48", PanchangamDayStartLocal: "2026-08-15T06:02:00+05:30", PanchangamDayEndLocal: "2026-08-16T06:02:00+05:30", SourceWarningJSON: "[]", BoundaryAuditJSON: "{}", RahuKalamJSON: "{}", YamagandamJSON: "{}", GulikaKalamJSON: "{}", DurmuhurthamJSON: "{}", VarjyamJSON: "{}", AbhijitJSON: "{}", Verified: "TRUE", RecordState: "ACTIVE", Version: 2 }] },
    })));
    const payload = await new HttpSyncTransport("https://api.example.test", fetcher).fetchBootstrap();
    expect(payload.records.panchangamDates?.[0]).toMatchObject({ id, gregorianDate: "2026-08-15", timezone: "Asia/Kolkata", panchangamProfileId: "fictional-thanjavur-vakya", calendarTradition: "VAKYA", vara: "SATURDAY", masa: "SHRAVANA", paksha: "KRISHNA", tithi: "ASHTAMI", tithiStartLocal: "2026-08-14T20:00:00+05:30", tithiEndLocal: "2026-08-15T20:00:00+05:30", nakshatra: "ROHINI", nakshatraStartLocal: "2026-08-15T01:00:00+05:30", nakshatraEndLocal: "2026-08-15T13:00:00+05:30", yoga: "FICTIONAL_YOGA", karana: "FICTIONAL_KARANA", isAmavasya: false, sourceVersion: "2026-v1", sourceRevision: "fictional-revision", sunriseLocal: "06:02", sunsetLocal: "18:48", panchangamDayStartLocal: "2026-08-15T06:02:00+05:30", panchangamDayEndLocal: "2026-08-16T06:02:00+05:30", sourceWarningJSON: "[]", boundaryAuditJSON: "{}", verified: true, version: 2 });
  });

  it("maps assignment projections without turning derived coverage into writable assignment state", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      environment: "production", dataset_generation: "generation-8", cursor: 8,
      records: { EventAssignments: [{ AssignmentID: id, EventID: "00000000-0000-4000-8000-000000000003", ColleagueID: "00000000-0000-4000-8000-000000000004", AssignedRole: "ASSISTANT", AssignmentStatus: "PENDING", AssistantNote: "Awaiting confirmation", Version: 2 }] },
    })));
    const payload = await new HttpSyncTransport("https://api.example.test", fetcher).fetchBootstrap();
    expect(payload.records.assignments?.[0]).toMatchObject({ id, eventId: "00000000-0000-4000-8000-000000000003", assignmentStatus: "PENDING", assistantNote: "Awaiting confirmation", version: 2 });
    expect(payload.records.assignments?.[0]).not.toHaveProperty("coverageStatus");
  });

  it("maps task progress and waiting context into the local cache shape", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      environment: "production", dataset_generation: "generation-9", cursor: 9,
      records: { Tasks: [{ TaskID: id, Title: "Confirm fictional details", RelatedEntityType: "EVENT", RelatedEntityID: "00000000-0000-4000-8000-000000000003", TaskStatus: "WAITING", IsBlocking: "TRUE", WaitingOn: "client confirmation", Version: 4 }] },
    })));
    const payload = await new HttpSyncTransport("https://api.example.test", fetcher).fetchBootstrap();
    expect(payload.records.tasks?.[0]).toMatchObject({ id, title: "Confirm fictional details", status: "WAITING", isBlocking: true, waitingOn: "client confirmation", version: 4 });
  });

  it("maps admin-only quarantined intake rows without turning them into clients", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      environment: "production", dataset_generation: "generation-10", cursor: 10,
      records: { IntakeRequests: [{ IntakeRequestID: id, RequestType: "NEW_CLIENT", SubmitterName: "Fictional Submitter", ClientName: "Fictional Intake Family", RequestedDate: "2026-08-15", IntakeStatus: "NEW", Notes: "Fictional request", Version: 1 }] },
    })));
    const payload = await new HttpSyncTransport("https://api.example.test", fetcher).fetchBootstrap();
    expect(payload.records.intakeRequests?.[0]).toMatchObject({ id, requestType: "NEW_CLIENT", intakeStatus: "NEW", clientName: "Fictional Intake Family" });
    expect(payload.records.clients).toBeUndefined();
  });

  it("maps operational risks separately from technical version conflicts", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      environment: "production", dataset_generation: "generation-11", cursor: 11,
      records: { DetectedConflicts: [{ ConflictID: id, EventID: "00000000-0000-4000-8000-000000000003", ConflictType: "TIME_BUFFER", Severity: "WARNING", ReasonCode: "TIME_BUFFER", ReasonText: "Fictional buffer is short.", SuggestedAction: "Review the schedule.", ConflictStatus: "OPEN", Version: 2 }] },
    })));
    const payload = await new HttpSyncTransport("https://api.example.test", fetcher).fetchBootstrap();
    expect(payload.records.detectedConflicts?.[0]).toMatchObject({ id, conflictType: "TIME_BUFFER", severity: "WARNING", reason: "Fictional buffer is short.", status: "OPEN", version: 2 });
    expect(payload.records.detectedConflicts?.[0]).not.toHaveProperty("httpStatus");
  });

  it("maps the admin-only Calendar projection queue into its cache shape", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      environment: "production", dataset_generation: "generation-12", cursor: 12,
      records: { CalendarSyncQueue: [{ QueueID: id, EventID: "00000000-0000-4000-8000-000000000003", Operation: "CREATE", Status: "FAILED", AttemptCount: 2, LastErrorCode: "CALENDAR_NOT_CONFIGURED", LastErrorMessage: "Fictional setup missing.", Version: 3 }] },
    })));
    const payload = await new HttpSyncTransport("https://api.example.test", fetcher).fetchBootstrap();
    expect(payload.records.calendarQueue?.[0]).toMatchObject({ id, eventId: "00000000-0000-4000-8000-000000000003", operation: "CREATE", status: "FAILED", attemptCount: 2, version: 3 });
  });

  it("maps series health reasons and freshness into the cache shape", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      environment: "production", dataset_generation: "generation-13", cursor: 13,
      records: { EventSeries: [{ EventSeriesID: id, ClientID: "00000000-0000-0000-0000-000000000009", Title: "Fictional series", SeriesHealthStatus: "WARNING", SeriesHealthReasonJSON: [{ code: "SOURCE_COVERAGE", explanation: "Fictional source coverage is short." }], LastCalculatedAt: "2026-08-08T00:00:00Z", Version: 2 }] },
    })));
    const payload = await new HttpSyncTransport("https://api.example.test", fetcher).fetchBootstrap();
    expect(payload.records.eventSeries?.[0]).toMatchObject({ id, clientId: "00000000-0000-0000-0000-000000000009", title: "Fictional series", health: "WARNING", healthReason: "Fictional source coverage is short.", version: 2 });
  });

  it("maps colleague and colleague-contact projections", async () => {
    const contactId = "00000000-0000-4000-8000-000000000002";
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      environment: "production", dataset_generation: "generation-14", cursor: 14,
      records: { Colleagues: [{ ColleagueID: id, DisplayName: "Fictional Ramesh", RoleDescription: "Assistant purohit", Area: "Whitefield", Notes: "Admin note", RecordState: "ACTIVE", Version: 2 }], ColleagueContacts: [{ ColleagueContactID: contactId, ColleagueID: id, ContactType: "PHONE", ContactValue: "+91 90000 00003", IsPrimary: "TRUE", WhatsAppEnabled: "TRUE", Version: 1 }] },
    })));
    const payload = await new HttpSyncTransport("https://api.example.test", fetcher).fetchBootstrap();
    expect(payload.records.colleagues?.[0]).toMatchObject({ id, displayName: "Fictional Ramesh", roleDescription: "Assistant purohit", version: 2 });
    expect(payload.records.colleagueDetails?.[0]).toMatchObject({ id: contactId, colleagueId: id, contactType: "PHONE", isPrimary: true, whatsAppEnabled: true });
  });

  it("preserves event operational calculation freshness", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      environment: "production", dataset_generation: "generation-15", cursor: 15,
      records: { Events: [{ EventID: id, ClientID: "00000000-0000-0000-0000-000000000009", Title: "Fictional ceremony", StartDateTimeUTC: "2026-08-08T04:30:00Z", Timezone: "Asia/Kolkata", Location: "Fictional venue", LifecycleStatus: "CONFIRMED", ClientConfirmationStatus: "CONFIRMED", AssistantCoverageStatus: "CONFIRMED", CoverageRequired: false, ReadinessStatus: "READY", ReadinessReasonJSON: [], LastOperationalCalculatedAt: "2026-08-08T00:00:00Z", Version: 2 }] },
    })));
    const payload = await new HttpSyncTransport("https://api.example.test", fetcher).fetchBootstrap();
    expect(payload.records.events?.[0]).toMatchObject({ id, lastOperationalCalculatedAt: "2026-08-08T00:00:00Z" });
  });

  it("maps admin-only user authorization projections", async () => {
    const id = "00000000-0000-0000-0000-000000000099";
    const transport = new HttpSyncTransport("https://api.example.test", async () => new Response(JSON.stringify({
      environment: "development", dataset_generation: "one", cursor: 1,
      records: { Users: [{ UserID: id, GoogleSubject: "fictional-subject", Email: "fictional@example.test", DisplayName: "Fictional Admin", Role: "ADMIN", Active: true, AuthorizationVersion: 3, Version: 4 }] },
    }), { status: 200, headers: { "Content-Type": "application/json" } }));
    const payload = await transport.fetchBootstrap();
    expect(payload.records.users?.[0]).toMatchObject({ id, email: "fictional@example.test", role: "ADMIN", active: true, authorizationVersion: 3, version: 4 });
  });

  it("maps the admin event-type catalog into the cache shape", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      environment: "production", dataset_generation: "generation-15", cursor: 15,
      records: { EventTypes: [{ EventTypeID: id, Name: "Fictional Homam", DefaultDurationMinutes: 60, DefaultRequirements: "Fictional requirements", RecordState: "ACTIVE", SortOrder: 1, Version: 2 }] },
    })));
    const payload = await new HttpSyncTransport("https://api.example.test", fetcher).fetchBootstrap();
    expect(payload.records.eventTypes?.[0]).toMatchObject({ id, name: "Fictional Homam", defaultDurationMinutes: 60, defaultRequirements: "Fictional requirements", sortOrder: 1, version: 2 });
  });

  it("normalizes string-valued event-type duration cells from Sheets", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({ environment: "production", dataset_generation: "generation-16", cursor: 16, records: { EventTypes: [{ EventTypeID: id, Name: "Fictional Puja", DefaultDurationMinutes: "75", SortOrder: "2", Version: "3" }] } })));
    const payload = await new HttpSyncTransport("https://api.example.test", fetcher).fetchBootstrap();
    expect(payload.records.eventTypes?.[0]).toMatchObject({ defaultDurationMinutes: 75, sortOrder: 2, version: 3 });
  });
});
