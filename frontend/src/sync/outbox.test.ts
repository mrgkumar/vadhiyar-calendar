import { afterEach, describe, expect, it, vi } from "vitest";
import { VadhiyarDatabase } from "../db/database";
import { applyBootstrap } from "./apply";
import { enqueueMutation, flushOutbox, IdempotencyMismatchError, MutationError, OutboxCoordinator, readOutboxSnapshot, retryDelayMs, retryMutation } from "./outbox";
import type { MutationTransport } from "./outbox";

const identity = { environment: "test", googleSubject: "outbox-user", datasetGeneration: "one" };
function database() { return new VadhiyarDatabase(identity); }

describe("offline mutation outbox", () => {
  let db: VadhiyarDatabase | undefined;
  let secondDb: VadhiyarDatabase | undefined;
  afterEach(async () => { if (db) await db.delete(); if (secondDb) await secondDb.delete(); });

  it("deduplicates the same request ID and rejects a mismatched retry", async () => {
    db = database();
    const request = { requestId: "request-1", entityType: "events" as const, entityId: "event-1", operation: "UPDATE" as const, baseVersion: 4, payload: { title: "Fictional update" } };
    const first = await enqueueMutation(db, request);
    expect(await enqueueMutation(db, request)).toMatchObject({ requestId: first.requestId });
    await expect(enqueueMutation(db, { ...request, payload: { title: "Different" } })).rejects.toBeInstanceOf(IdempotencyMismatchError);
  });

  it("allows CREATE to wait for a server-generated authoritative ID", async () => {
    db = database();
    const mutation = await enqueueMutation(db, { requestId: "server-id", entityType: "events", operation: "CREATE", payload: { title: "Fictional" } });
    expect(mutation.entityId).toBeUndefined();
    await expect(enqueueMutation(db, { requestId: "needs-id", entityType: "events", operation: "UPDATE", baseVersion: 1, payload: {} })).rejects.toMatchObject({ code: "VERSION_AND_ID_REQUIRED" });
  });

  it("supports safe optimistic state while retaining the outbox record", async () => {
    db = database();
    await applyBootstrap(db, { cursor: 1, datasetGeneration: "one", records: { events: [{ id: "event-1", time: "06:30", title: "Before", client: "Fictional", location: "Venue", lifecycleStatus: "CONFIRMED", readinessStatus: "READY", version: 1 }] } }, { environment: "test", subject: "outbox-user" });
    await enqueueMutation(db, { requestId: "request-1", entityType: "events", entityId: "event-1", operation: "UPDATE", baseVersion: 1, payload: { title: "Optimistic" } }, true);
    expect(await db.events.get("event-1")).toMatchObject({ title: "Optimistic", client: "Fictional", readinessStatus: "READY" });
    expect(await db.pendingMutations.count()).toBe(1);
  });

  it("retries transient failures and does not retry version conflicts", async () => {
    db = database();
    await applyBootstrap(db, { cursor: 1, datasetGeneration: "one", records: {} }, { environment: "test", subject: "outbox-user" });
    await enqueueMutation(db, { requestId: "transient", entityType: "events", entityId: "event-1", operation: "CREATE", payload: { title: "Fictional" } });
    await enqueueMutation(db, { requestId: "conflict", entityType: "events", entityId: "event-2", operation: "UPDATE", baseVersion: 1, payload: { title: "Fictional" } });
    const transport: MutationTransport = { send: vi.fn(async (request) => { if (request.requestId === "transient") throw new MutationError("RATE_LIMITED", 429); throw new MutationError("VERSION_CONFLICT", 409); }) };
    const summary = await flushOutbox(db, transport, new Date("2026-08-07T10:00:00Z"), () => 0.5);
    expect(summary.retried).toBe(1);
    expect(summary.needsReview).toBe(1);
    expect((await db.pendingMutations.get("conflict"))?.status).toBe("NEEDS_REVIEW");
    expect((await db.pendingMutations.get("transient"))?.retryCount).toBe(1);
  });

  it("rolls back an optimistic update after a permanent failure", async () => {
    db = database();
    await applyBootstrap(db, { cursor: 1, datasetGeneration: "one", records: { events: [{ id: "event-1", time: "06:30", title: "Authoritative", client: "Fictional", location: "Venue", lifecycleStatus: "CONFIRMED", readinessStatus: "READY", version: 3 }] } }, { environment: "test", subject: "outbox-user" });
    await enqueueMutation(db, { requestId: "rollback", entityType: "events", entityId: "event-1", operation: "UPDATE", baseVersion: 3, payload: { title: "Optimistic" } }, true);
    expect((await db.events.get("event-1"))?.title).toBe("Optimistic");

    const transport: MutationTransport = { send: vi.fn(async () => { throw new MutationError("VERSION_CONFLICT", 409); }) };
    await flushOutbox(db, transport);
    expect((await db.events.get("event-1"))?.title).toBe("Authoritative");
    expect((await db.pendingMutations.get("rollback"))?.status).toBe("NEEDS_REVIEW");
  });

  it("removes an optimistically created row after a permanent failure", async () => {
    db = database();
    await applyBootstrap(db, { cursor: 1, datasetGeneration: "one", records: {} }, { environment: "test", subject: "outbox-user" });
    await enqueueMutation(db, { requestId: "rollback-create", entityType: "events", entityId: "event-new", operation: "CREATE", payload: { title: "Optimistic" } }, true);
    expect(await db.events.get("event-new")).toMatchObject({ title: "Optimistic" });
    const transport: MutationTransport = { send: vi.fn(async () => { throw new MutationError("VALIDATION_FAILED", 422); }) };
    await flushOutbox(db, transport);
    expect(await db.events.get("event-new")).toBeUndefined();
  });

  it("reconciles an accepted canonical response and removes the mutation", async () => {
    db = database();
    await applyBootstrap(db, { cursor: 1, datasetGeneration: "one", records: {} }, { environment: "test", subject: "outbox-user" });
    await enqueueMutation(db, { requestId: "accepted", entityType: "events", entityId: "event-1", operation: "CREATE", payload: { title: "Local" } });
    const transport: MutationTransport = { send: vi.fn(async (request) => {
      expect(request).not.toHaveProperty("optimisticPrevious");
      expect(request).not.toHaveProperty("createdAt");
      return { cursor: 2, datasetGeneration: "one", change: { operation: "UPSERT" as const, entityType: "events" as const, entityId: "event-1", payload: { id: "event-1", time: "06:30", title: "Canonical", client: "Fictional", location: "Venue", lifecycleStatus: "CONFIRMED", readinessStatus: "READY" } } };
    }) };
    expect((await flushOutbox(db, transport)).succeeded).toBe(1);
    expect(await db.pendingMutations.count()).toBe(0);
    expect((await db.events.get("event-1"))?.title).toBe("Canonical");
    expect((await db.syncState.get("current"))?.cursor).toBe(2);
  });

  it("uses capped exponential backoff with injected jitter", () => {
    expect(retryDelayMs(1, () => 0.5)).toBe(1000);
    expect(retryDelayMs(2, () => 0.5)).toBe(2000);
    expect(retryDelayMs(20, () => 0.5)).toBe(60000);
  });

  it("summarizes durable review state and allows explicit retry", async () => {
    db = database();
    await enqueueMutation(db, { requestId: "review", entityType: "events", entityId: "event-1", operation: "UPDATE", baseVersion: 1, payload: {} });
    await db.pendingMutations.update("review", { status: "NEEDS_REVIEW", lastError: "VERSION_CONFLICT" });
    expect(await readOutboxSnapshot(db)).toMatchObject({ pending: 0, needsReview: 1 });
    await retryMutation(db, "review");
    expect(await readOutboxSnapshot(db)).toMatchObject({ pending: 1, needsReview: 0 });
  });

  it("broadcasts non-authoritative outbox signals between cache tabs", async () => {
    const name = `outbox-test-${Math.random()}`;
    const sender = new OutboxCoordinator(name);
    const receiver = new OutboxCoordinator(name);
    const signal = new Promise<{ type: string; requestId?: string }>((resolve) => receiver.subscribe(resolve));
    sender.announce({ type: "MUTATION_ENQUEUED", requestId: "fictional-request" });
    await expect(signal).resolves.toMatchObject({ type: "MUTATION_ENQUEUED", requestId: "fictional-request" });
    sender.close();
    receiver.close();
  });

  it("allows only one tab to flush a shared queue at a time", async () => {
    db = database();
    secondDb = database();
    await applyBootstrap(db, { cursor: 1, datasetGeneration: "one", records: {} }, { environment: "test", subject: "outbox-user" });
    await enqueueMutation(db, { requestId: "shared-flush", entityType: "events", operation: "CREATE", payload: { title: "Fictional" } });
    let releaseTransport!: () => void;
    const transportStarted = new Promise<void>((resolve) => { releaseTransport = resolve; });
    const first = flushOutbox(db, {
      send: async () => { await transportStarted; return { cursor: 2, datasetGeneration: "one", change: { operation: "UPSERT" as const, entityType: "events" as const, entityId: "event-1", payload: { id: "event-1", title: "Canonical" } } }; },
    });
    await new Promise((resolve) => globalThis.setTimeout(resolve, 10));
    await expect(flushOutbox(secondDb, { send: async () => { throw new Error("second tab must not send"); } })).resolves.toMatchObject({ skipped: true });
    releaseTransport();
    await expect(first).resolves.toMatchObject({ succeeded: 1, skipped: false });
  });

  it("takes over an expired flush lease", async () => {
    db = database();
    await applyBootstrap(db, { cursor: 1, datasetGeneration: "one", records: {} }, { environment: "test", subject: "outbox-user" });
    await db.outboxLeases.put({ id: "flush", owner: "crashed-tab", expiresAt: "2026-08-08T05:00:00.000Z" });
    await enqueueMutation(db, { requestId: "expired-lease", entityType: "events", operation: "CREATE", payload: { title: "Fictional" } });
    const result = await flushOutbox(db, { send: async () => ({ cursor: 2, datasetGeneration: "one", change: { operation: "UPSERT" as const, entityType: "events" as const, entityId: "event-2", payload: { id: "event-2", title: "Canonical" } } }) }, new Date("2026-08-08T06:00:00.000Z"));
    expect(result).toMatchObject({ succeeded: 1, skipped: false });
  });
});
