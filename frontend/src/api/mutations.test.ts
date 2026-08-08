import { describe, expect, it, vi } from "vitest";
import { HttpMutationTransport } from "./mutations";
import type { MutationRequest } from "../sync/outbox";
import type { SyncTransport } from "../sync/types";

const eventId = "00000000-0000-4000-8000-000000000001";

function syncTransport(entityType: "events" | "clients" | "eventSeries" | "intakeRequests" | "detectedConflicts" | "calendarQueue" | "colleagueDetails" | "clientDetails" | "assignments" | "eventTypes" | "clientImportantDates" = "events"): SyncTransport {
  return {
    fetchBootstrap: vi.fn(),
    fetchDelta: vi.fn(async () => ({
      cursor: 3,
      datasetGeneration: "fixture-1",
      hasMore: false,
      changes: [{ operation: "UPSERT" as const, entityType, entityId: eventId, recordVersion: 2, detailVersion: 2, payload: { id: eventId } }],
    })),
  };
}

describe("HttpMutationTransport", () => {
  it("sends an idempotent event mutation and returns its authoritative delta", async () => {
    Object.defineProperty(document, "cookie", { configurable: true, value: "vadhiyar_csrf=fictional-csrf" });
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({ event_id: eventId, version: 2 }), { status: 200 }));
    const request: MutationRequest & { idempotencyKey: string } = {
      requestId: "00000000-0000-4000-8000-000000000002", entityType: "events", entityId: eventId,
      operation: "UPDATE", baseVersion: 1, payload: { title: "Fictional update" }, idempotencyKey: "00000000-0000-4000-8000-000000000002",
    };
    const result = await new HttpMutationTransport("https://api.example.test", syncTransport(), async () => 2, fetcher).send(request);
    expect(result).toMatchObject({ cursor: 3, datasetGeneration: "fixture-1", change: { entityId: eventId } });
    expect(fetcher).toHaveBeenCalledWith("https://api.example.test/api/v1/events/00000000-0000-4000-8000-000000000001", expect.objectContaining({ method: "PATCH", credentials: "include", body: JSON.stringify(request.payload), headers: expect.objectContaining({ "Idempotency-Key": request.idempotencyKey, "If-Match-Version": "1", "X-CSRF-Token": "fictional-csrf" }) }));
  });

  it("returns every fetched change when the target shares a delta page", async () => {
    Object.defineProperty(document, "cookie", { configurable: true, value: "vadhiyar_csrf=fictional-csrf" });
    const relatedId = "00000000-0000-0000-0000-000000000003";
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({ event_id: eventId, version: 2 }), { status: 200 }));
    const transport: SyncTransport = {
      fetchBootstrap: vi.fn(),
      fetchDelta: vi.fn(async () => ({ cursor: 4, datasetGeneration: "fixture-1", hasMore: false, changes: [
        { operation: "UPSERT" as const, entityType: "detectedConflicts" as const, entityId: relatedId, payload: { id: relatedId }, recordVersion: 2, detailVersion: 2 },
        { operation: "UPSERT" as const, entityType: "events" as const, entityId: eventId, payload: { id: eventId }, recordVersion: 2, detailVersion: 2 },
      ] })),
    };
    const request: MutationRequest & { idempotencyKey: string } = { requestId: "related-change", entityType: "events", entityId: eventId, operation: "UPDATE", baseVersion: 1, payload: {}, idempotencyKey: "related-change" };
    const result = await new HttpMutationTransport("https://api.example.test", transport, async () => 2, fetcher).send(request);
    expect(result.change.entityId).toBe(eventId);
    expect(result.changes?.map((item) => item.entityId)).toEqual([relatedId, eventId]);
  });

  it("uses the server-generated ID for CREATE", async () => {
    Object.defineProperty(document, "cookie", { configurable: true, value: "vadhiyar_csrf=fictional-csrf" });
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({ event_id: eventId, version: 1 }), { status: 201 }));
    const request: MutationRequest & { idempotencyKey: string } = { requestId: "create", entityType: "events", operation: "CREATE", payload: { title: "Fictional" }, idempotencyKey: "create" };
    const result = await new HttpMutationTransport("https://api.example.test", syncTransport(), async () => 2, fetcher).send(request);
    expect(result.change.entityId).toBe(eventId);
  });

  it("sends the cross-resource client creation contract", async () => {
    Object.defineProperty(document, "cookie", { configurable: true, value: "vadhiyar_csrf=fictional-csrf" });
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({ client_id: eventId, contact_ids: [eventId], version: 1 }), { status: 201 }));
    const payload = { client: { displayName: "Fictional Family", recordState: "ACTIVE" }, contacts: [{ contactType: "PHONE", contactValue: "+91 90000 00009", isPrimary: true, whatsAppEnabled: true }] };
    const request: MutationRequest & { idempotencyKey: string } = { requestId: "client-create", entityType: "clients", operation: "CREATE", payload, idempotencyKey: "client-create" };
    await new HttpMutationTransport("https://api.example.test", syncTransport("clients"), async () => 2, fetcher).send(request);
    expect(fetcher).toHaveBeenCalledWith("https://api.example.test/api/v1/clients", expect.objectContaining({ method: "POST", body: JSON.stringify(payload) }));
  });

  it("maps version conflicts without retrying them", async () => {
    Object.defineProperty(document, "cookie", { configurable: true, value: "vadhiyar_csrf=fictional-csrf" });
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({ detail: "VERSION_CONFLICT" }), { status: 409 }));
    const request: MutationRequest & { idempotencyKey: string } = { requestId: "conflict", entityType: "events", entityId: eventId, operation: "UPDATE", baseVersion: 1, payload: { title: "Fictional" }, idempotencyKey: "conflict" };
    await expect(new HttpMutationTransport("https://api.example.test", syncTransport(), async () => 2, fetcher).send(request)).rejects.toMatchObject({ code: "VERSION_CONFLICT", status: 409 });
  });

  it("fails before network access when the browser-readable CSRF cookie is absent", async () => {
    Object.defineProperty(document, "cookie", { configurable: true, value: "" });
    const fetcher = vi.fn<typeof fetch>();
    const request: MutationRequest & { idempotencyKey: string } = { requestId: "request", entityType: "events", entityId: eventId, operation: "DELETE", baseVersion: 2, payload: {}, idempotencyKey: "request" };
    await expect(new HttpMutationTransport("https://api.example.test", syncTransport(), async () => 2, fetcher).send(request)).rejects.toMatchObject({ code: "CSRF_TOKEN_MISSING", status: 403 });
    expect(fetcher).not.toHaveBeenCalled();
  });

  it("uses the protected intake review endpoint for an outbox update", async () => {
    Object.defineProperty(document, "cookie", { configurable: true, value: "vadhiyar_csrf=fictional-csrf" });
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({ intake_request_id: eventId, version: 2 }), { status: 200 }));
    const request: MutationRequest & { idempotencyKey: string } = { requestId: "intake-review", entityType: "intakeRequests", entityId: eventId, operation: "UPDATE", baseVersion: 1, payload: { action: "REVIEW", mappedFields: {} }, idempotencyKey: "intake-review" };
    const result = await new HttpMutationTransport("https://api.example.test", syncTransport("intakeRequests"), async () => 2, fetcher).send(request);
    expect(result.change.entityId).toBe(eventId);
    expect(fetcher).toHaveBeenCalledWith(`https://api.example.test/api/v1/intake-requests/${eventId}/review`, expect.objectContaining({ method: "POST", body: JSON.stringify(request.payload) }));
  });

  it("sends an operational-risk status update to the conflicts endpoint", async () => {
    Object.defineProperty(document, "cookie", { configurable: true, value: "vadhiyar_csrf=fictional-csrf" });
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({ conflict_id: eventId, version: 2 }), { status: 200 }));
    const request: MutationRequest & { idempotencyKey: string } = { requestId: "conflict-status", entityType: "detectedConflicts", entityId: eventId, operation: "UPDATE", baseVersion: 1, payload: { conflictStatus: "ACKNOWLEDGED" }, idempotencyKey: "conflict-status" };
    await new HttpMutationTransport("https://api.example.test", syncTransport("detectedConflicts"), async () => 2, fetcher).send(request);
    expect(fetcher).toHaveBeenCalledWith(`https://api.example.test/api/v1/conflicts/${eventId}`, expect.objectContaining({ method: "PATCH", body: JSON.stringify(request.payload), headers: expect.objectContaining({ "If-Match-Version": "1" }) }));
  });

  it("sends a Calendar queue retry to the protected retry endpoint", async () => {
    Object.defineProperty(document, "cookie", { configurable: true, value: "vadhiyar_csrf=fictional-csrf" });
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({ queue_id: eventId, version: 2 }), { status: 200 }));
    const request: MutationRequest & { idempotencyKey: string } = { requestId: "calendar-retry", entityType: "calendarQueue", entityId: eventId, operation: "UPDATE", baseVersion: 1, payload: {}, idempotencyKey: "calendar-retry" };
    await new HttpMutationTransport("https://api.example.test", syncTransport("calendarQueue"), async () => 2, fetcher).send(request);
    expect(fetcher).toHaveBeenCalledWith(`https://api.example.test/api/v1/calendar/queue/${eventId}/retry`, expect.objectContaining({ method: "POST", body: JSON.stringify({}), headers: expect.objectContaining({ "If-Match-Version": "1" }) }));
  });

  it("sends approved recurrence reconciliation to its protected endpoint", async () => {
    Object.defineProperty(document, "cookie", { configurable: true, value: "vadhiyar_csrf=fictional-csrf" });
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({ series_id: eventId, version: 4 }), { status: 200 }));
    const payload = { patch: { endDate: "2026-08-31" }, previewFingerprint: "a".repeat(64), approved: true };
    const request: MutationRequest & { idempotencyKey: string } = { requestId: "series-reconcile", entityType: "eventSeries", entityId: eventId, operation: "UPDATE", baseVersion: 3, payload, idempotencyKey: "series-reconcile" };
    await new HttpMutationTransport("https://api.example.test", syncTransport("eventSeries"), async () => 2, fetcher).send(request);
    expect(fetcher).toHaveBeenCalledWith(`https://api.example.test/api/v1/event-series/${eventId}/reconcile`, expect.objectContaining({ method: "POST", body: JSON.stringify(payload), headers: expect.objectContaining({ "If-Match-Version": "3" }) }));
  });

  it("sends colleague contact creation to the nested contact endpoint", async () => {
    Object.defineProperty(document, "cookie", { configurable: true, value: "vadhiyar_csrf=fictional-csrf" });
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({ contact_id: eventId, version: 1 }), { status: 201 }));
    const colleagueId = "00000000-0000-4000-8000-000000000003";
    const payload = { colleagueId, contactType: "PHONE", contactValue: "+91 90000 00003", isPrimary: true, whatsAppEnabled: true };
    const request: MutationRequest & { idempotencyKey: string } = { requestId: "colleague-contact-create", entityType: "colleagueDetails", operation: "CREATE", payload, idempotencyKey: "colleague-contact-create" };
    await new HttpMutationTransport("https://api.example.test", syncTransport("colleagueDetails"), async () => 2, fetcher).send(request);
    expect(fetcher).toHaveBeenCalledWith(`https://api.example.test/api/v1/colleagues/${colleagueId}/contacts`, expect.objectContaining({ method: "POST", body: JSON.stringify(payload) }));
  });

  it("sends colleague contact updates and archives to the scoped nested endpoint", async () => {
    Object.defineProperty(document, "cookie", { configurable: true, value: "vadhiyar_csrf=fictional-csrf" });
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({ contact_id: eventId, version: 2 }), { status: 200 }));
    const colleagueId = "00000000-0000-4000-8000-000000000003";
    const update: MutationRequest & { idempotencyKey: string } = { requestId: "colleague-contact-update", entityType: "colleagueDetails", entityId: eventId, operation: "UPDATE", baseVersion: 1, payload: { colleagueId, contactValue: "+91 90000 00004" }, idempotencyKey: "colleague-contact-update" };
    await new HttpMutationTransport("https://api.example.test", syncTransport("colleagueDetails"), async () => 2, fetcher).send(update);
    expect(fetcher).toHaveBeenCalledWith(`https://api.example.test/api/v1/colleagues/${colleagueId}/contacts/${eventId}`, expect.objectContaining({ method: "PATCH" }));
    fetcher.mockResolvedValue(new Response(null, { status: 204 }));
    const archive = { ...update, requestId: "colleague-contact-archive", idempotencyKey: "colleague-contact-archive", operation: "DELETE" as const, baseVersion: 2, payload: { colleagueId } };
    await new HttpMutationTransport("https://api.example.test", syncTransport("colleagueDetails"), async () => 2, fetcher).send(archive);
    expect(fetcher).toHaveBeenCalledWith(`https://api.example.test/api/v1/colleagues/${colleagueId}/contacts/${eventId}`, expect.objectContaining({ method: "DELETE" }));
  });

  it("sends assignment creation to the assignments endpoint", async () => {
    Object.defineProperty(document, "cookie", { configurable: true, value: "vadhiyar_csrf=fictional-csrf" });
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({ assignment_id: eventId, version: 1 }), { status: 201 }));
    const payload = { eventId, colleagueId: "00000000-0000-4000-8000-000000000003", assignedRole: "ASSISTANT", assignmentStatus: "PENDING" };
    const request: MutationRequest & { idempotencyKey: string } = { requestId: "assignment-create", entityType: "assignments", operation: "CREATE", payload, idempotencyKey: "assignment-create" };
    await new HttpMutationTransport("https://api.example.test", syncTransport("assignments"), async () => 2, fetcher).send(request);
    expect(fetcher).toHaveBeenCalledWith("https://api.example.test/api/v1/assignments", expect.objectContaining({ method: "POST", body: JSON.stringify(payload) }));
  });

  it("sends assignment role updates to the assignment PATCH endpoint", async () => {
    Object.defineProperty(document, "cookie", { configurable: true, value: "vadhiyar_csrf=fictional-csrf" });
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({ assignment_id: eventId, version: 2 }), { status: 200 }));
    const payload = { assignedRole: "LEAD", assignmentStatus: "CONFIRMED", assistantNote: "Fictional role correction" };
    const request: MutationRequest & { idempotencyKey: string } = { requestId: "assignment-update", entityType: "assignments", entityId: eventId, operation: "UPDATE", baseVersion: 1, payload, idempotencyKey: "assignment-update" };
    await new HttpMutationTransport("https://api.example.test", syncTransport("assignments"), async () => 2, fetcher).send(request);
    expect(fetcher).toHaveBeenCalledWith(`https://api.example.test/api/v1/assignments/${eventId}`, expect.objectContaining({ method: "PATCH", body: JSON.stringify(payload) }));
  });

  it("sends recurring-series creation to the event-series endpoint", async () => {
    Object.defineProperty(document, "cookie", { configurable: true, value: "vadhiyar_csrf=fictional-csrf" });
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({ series_id: eventId, version: 1 }), { status: 201 }));
    const payload = { clientId: eventId, title: "Fictional annual observance", recurrenceMode: "GREGORIAN_ANNUAL_DATE", recurrenceConfig: {}, startDate: "2026-09-01", defaultStartTime: "09:00:00", defaultDurationMinutes: 60, defaultMapsUrl: "https://maps.example.test/fictional-series", defaultRequirements: "Fictional series requirements", defaultCoverageRequired: true };
    const request: MutationRequest & { idempotencyKey: string } = { requestId: "series-create", entityType: "eventSeries", operation: "CREATE", payload, idempotencyKey: "series-create" };
    await new HttpMutationTransport("https://api.example.test", syncTransport("eventSeries"), async () => 2, fetcher).send(request);
    expect(fetcher).toHaveBeenCalledWith("https://api.example.test/api/v1/event-series", expect.objectContaining({ method: "POST", body: JSON.stringify(payload) }));
  });

  it("sends recurring-series generation to the idempotent generate endpoint", async () => {
    Object.defineProperty(document, "cookie", { configurable: true, value: "vadhiyar_csrf=fictional-csrf" });
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({ series_id: eventId, version: 2 }), { status: 200 }));
    const payload = { generate: true };
    const request: MutationRequest & { idempotencyKey: string } = { requestId: "series-generate", entityType: "eventSeries", entityId: eventId, operation: "UPDATE", baseVersion: 1, payload, idempotencyKey: "series-generate" };
    await new HttpMutationTransport("https://api.example.test", syncTransport("eventSeries"), async () => 2, fetcher).send(request);
    expect(fetcher).toHaveBeenCalledWith(`https://api.example.test/api/v1/event-series/${eventId}/generate`, expect.objectContaining({ method: "POST", body: JSON.stringify(payload) }));
  });

  it("rejects generic recurring-series updates before network access", async () => {
    const fetcher = vi.fn<typeof fetch>();
    const request: MutationRequest & { idempotencyKey: string } = {
      requestId: "series-generic-update", entityType: "eventSeries", entityId: eventId,
      operation: "UPDATE", baseVersion: 1, payload: { endDate: "2027-08-08" }, idempotencyKey: "series-generic-update",
    };
    await expect(new HttpMutationTransport("https://api.example.test", syncTransport("eventSeries"), async () => 1, fetcher).send(request))
      .rejects.toMatchObject({ code: "SERIES_RECONCILIATION_REQUIRED" });
    expect(fetcher).not.toHaveBeenCalled();
  });

  it("sends event-type creation to the admin catalog endpoint", async () => {
    Object.defineProperty(document, "cookie", { configurable: true, value: "vadhiyar_csrf=fictional-csrf" });
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({ event_type_id: eventId, version: 1 }), { status: 201 }));
    const payload = { name: "Fictional Homam", defaultDurationMinutes: 60, recordState: "ACTIVE", sortOrder: 0 };
    const request: MutationRequest & { idempotencyKey: string } = { requestId: "event-type-create", entityType: "eventTypes", operation: "CREATE", payload, idempotencyKey: "event-type-create" };
    await new HttpMutationTransport("https://api.example.test", syncTransport("eventTypes"), async () => 2, fetcher).send(request);
    expect(fetcher).toHaveBeenCalledWith("https://api.example.test/api/v1/event-types", expect.objectContaining({ method: "POST", body: JSON.stringify(payload) }));
  });

  it("sends important-date creation to the nested client endpoint", async () => {
    Object.defineProperty(document, "cookie", { configurable: true, value: "vadhiyar_csrf=fictional-csrf" });
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({ important_date_id: eventId, version: 1 }), { status: 201 }));
    const clientId = "00000000-0000-4000-8000-000000000003";
    const payload = { clientId, label: "Fictional anniversary", dateMode: "GREGORIAN_ANNUAL", gregorianMonth: 8, gregorianDay: 15 };
    const request: MutationRequest & { idempotencyKey: string } = { requestId: "important-date-create", entityType: "clientImportantDates", operation: "CREATE", payload, idempotencyKey: "important-date-create" };
    await new HttpMutationTransport("https://api.example.test", syncTransport("clientImportantDates"), async () => 2, fetcher).send(request);
    expect(fetcher).toHaveBeenCalledWith(`https://api.example.test/api/v1/clients/${clientId}/important-dates`, expect.objectContaining({ method: "POST", body: JSON.stringify(payload) }));
  });

  it("sends important-date updates and archives to the scoped nested endpoint", async () => {
    Object.defineProperty(document, "cookie", { configurable: true, value: "vadhiyar_csrf=fictional-csrf" });
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({ important_date_id: eventId, version: 2 }), { status: 200 }));
    const clientId = "00000000-0000-4000-8000-000000000003";
    const update: MutationRequest & { idempotencyKey: string } = { requestId: "important-date-update", entityType: "clientImportantDates", entityId: eventId, operation: "UPDATE", baseVersion: 1, payload: { clientId, label: "Updated fictional date" }, idempotencyKey: "important-date-update" };
    await new HttpMutationTransport("https://api.example.test", syncTransport("clientImportantDates"), async () => 2, fetcher).send(update);
    expect(fetcher).toHaveBeenCalledWith(`https://api.example.test/api/v1/clients/${clientId}/important-dates/${eventId}`, expect.objectContaining({ method: "PATCH" }));
    fetcher.mockResolvedValue(new Response(null, { status: 204 }));
    const archive = { ...update, requestId: "important-date-archive", idempotencyKey: "important-date-archive", operation: "DELETE" as const, baseVersion: 2, payload: { clientId } };
    await new HttpMutationTransport("https://api.example.test", syncTransport("clientImportantDates"), async () => 2, fetcher).send(archive);
    expect(fetcher).toHaveBeenCalledWith(`https://api.example.test/api/v1/clients/${clientId}/important-dates/${eventId}`, expect.objectContaining({ method: "DELETE" }));
  });

  it("sends client contact creation to the nested contacts endpoint", async () => {
    Object.defineProperty(document, "cookie", { configurable: true, value: "vadhiyar_csrf=fictional-csrf" });
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({ contact_id: eventId, version: 1 }), { status: 201 }));
    const clientId = "00000000-0000-4000-8000-000000000003";
    const payload = { clientId, contactType: "PHONE", contactValue: "+91 90000 00009", isPrimary: false, whatsAppEnabled: true };
    const request: MutationRequest & { idempotencyKey: string } = { requestId: "client-contact-create", entityType: "clientDetails", operation: "CREATE", payload, idempotencyKey: "client-contact-create" };
    await new HttpMutationTransport("https://api.example.test", syncTransport("clientDetails"), async () => 2, fetcher).send(request);
    expect(fetcher).toHaveBeenCalledWith(`https://api.example.test/api/v1/clients/${clientId}/contacts`, expect.objectContaining({ method: "POST", body: JSON.stringify(payload) }));
  });

  it("sends client contact archival to the nested contacts endpoint", async () => {
    Object.defineProperty(document, "cookie", { configurable: true, value: "vadhiyar_csrf=fictional-csrf" });
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(null, { status: 204 }));
    const clientId = "00000000-0000-4000-8000-000000000003";
    const contactId = eventId;
    const request: MutationRequest & { idempotencyKey: string } = { requestId: "client-contact-archive", entityType: "clientDetails", entityId: contactId, operation: "DELETE", baseVersion: 2, payload: { clientId }, idempotencyKey: "client-contact-archive" };
    await new HttpMutationTransport("https://api.example.test", syncTransport("clientDetails"), async () => 2, fetcher).send(request);
    expect(fetcher).toHaveBeenCalledWith(`https://api.example.test/api/v1/clients/${clientId}/contacts/${contactId}`, expect.objectContaining({ method: "DELETE", headers: expect.objectContaining({ "If-Match-Version": "2" }) }));
  });

  it("sends client contact updates with the owning client scope and version", async () => {
    Object.defineProperty(document, "cookie", { configurable: true, value: "vadhiyar_csrf=fictional-csrf" });
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({ contact_id: eventId, version: 3 }), { status: 200 }));
    const clientId = "00000000-0000-4000-8000-000000000003";
    const contactId = eventId;
    const payload = { clientId, contactValue: "+91 90000 00008", whatsAppEnabled: false };
    const request: MutationRequest & { idempotencyKey: string } = { requestId: "client-contact-update", entityType: "clientDetails", operation: "UPDATE", entityId: contactId, baseVersion: 2, payload, idempotencyKey: "client-contact-update" };
    await new HttpMutationTransport("https://api.example.test", syncTransport("clientDetails"), async () => 2, fetcher).send(request);
    expect(fetcher).toHaveBeenCalledWith(`https://api.example.test/api/v1/clients/${clientId}/contacts/${contactId}`, expect.objectContaining({ method: "PATCH", body: JSON.stringify(payload), headers: expect.objectContaining({ "If-Match-Version": "2" }) }));
  });
});
