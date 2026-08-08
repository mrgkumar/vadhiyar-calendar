import { afterEach, describe, expect, it } from "vitest";
import { VadhiyarDatabase } from "../db/database";
import { applyBootstrap } from "./apply";
import { flushOutboxInBackground, reconcileInBackground } from "./background";
import { enqueueMutation } from "./outbox";
import type { SyncTransport } from "./types";

const identity = { environment: "test", googleSubject: "background-user", datasetGeneration: "one" };

describe("background synchronization", () => {
  let db: VadhiyarDatabase | undefined;
  afterEach(async () => { if (db) await db.delete(); });

  it("applies a delta after cached state is already available", async () => {
    db = new VadhiyarDatabase(identity);
    await applyBootstrap(db, { cursor: 1, datasetGeneration: "one", records: { events: [{ id: "event-1", time: "06:30", title: "Cached", client: "Fictional", location: "Venue", lifecycleStatus: "CONFIRMED", readinessStatus: "READY", version: 1 }] } }, { environment: "test", subject: identity.googleSubject });
    const transport: SyncTransport = { fetchBootstrap: async () => ({ cursor: 1, datasetGeneration: "one", records: {} }), fetchDelta: async () => ({ cursor: 2, datasetGeneration: "one", changes: [{ operation: "UPSERT", entityType: "events", entityId: "event-1", payload: { id: "event-1", time: "07:00", title: "Updated", client: "Fictional", location: "Venue", lifecycleStatus: "CONFIRMED", readinessStatus: "READY" } }] }) };
    const result = await reconcileInBackground(db, transport);
    expect(result.status).toBe("SYNCED");
    expect((await db.events.get("event-1"))?.title).toBe("Updated");
  });

  it("keeps cached data and reports failure when the background request fails", async () => {
    db = new VadhiyarDatabase(identity);
    await applyBootstrap(db, { cursor: 1, datasetGeneration: "one", records: { events: [{ id: "event-1", time: "06:30", title: "Cached", client: "Fictional", location: "Venue", lifecycleStatus: "CONFIRMED", readinessStatus: "READY", version: 1 }] } }, { environment: "test", subject: identity.googleSubject });
    const result = await reconcileInBackground(db, { fetchBootstrap: async () => ({ cursor: 1, datasetGeneration: "one", records: {} }), fetchDelta: async () => { throw new Error("offline"); } });
    expect(result.status).toBe("FAILED");
    expect((await db.events.get("event-1"))?.title).toBe("Cached");
  });

  it("recovers a cursor reset through a fresh atomic bootstrap", async () => {
    db = new VadhiyarDatabase(identity);
    await applyBootstrap(db, { cursor: 9, datasetGeneration: "one", records: { events: [{ id: "event-old", time: "06:30", title: "Stale fictional ceremony", client: "Fictional", location: "Venue", lifecycleStatus: "CONFIRMED", readinessStatus: "READY", version: 1 }] } }, { environment: identity.environment, subject: identity.googleSubject });
    const transport: SyncTransport = {
      fetchDelta: async () => ({ cursor: 0, datasetGeneration: "one", resetRequired: true, changes: [] }),
      fetchBootstrap: async () => ({ cursor: 12, datasetGeneration: "two", records: { events: [{ id: "event-new", time: "07:00", title: "Current fictional ceremony", client: "Fictional", location: "Venue", lifecycleStatus: "CONFIRMED", readinessStatus: "READY", version: 2 }] } }),
    };

    const result = await reconcileInBackground(db, transport);
    expect(result.status).toBe("RESET_REQUIRED");
    expect((await db.events.get("event-old"))?.title).toBe("Stale fictional ceremony");
    expect((await db.syncState.get("current"))?.datasetGeneration).toBe("one");
  });

  it("replaces the cache partition when a reset callback is supplied", async () => {
    db = new VadhiyarDatabase(identity);
    await applyBootstrap(db, { cursor: 9, datasetGeneration: "one", records: {} }, { environment: identity.environment, subject: identity.googleSubject });
    const replacement = new VadhiyarDatabase({ ...identity, datasetGeneration: "two" });
    const transport: SyncTransport = {
      fetchDelta: async () => ({ cursor: 0, datasetGeneration: "two", resetRequired: true, changes: [] }),
      fetchBootstrap: async () => ({ cursor: 12, datasetGeneration: "two", records: {} }),
    };
    const result = await reconcileInBackground(db, transport, async () => replacement);
    expect(result.status).toBe("SYNCED");
    expect(result.replacement).toBe(replacement);
    await replacement.delete();
  });

  it("flushes through an injected mutation transport after cached state exists", async () => {
    db = new VadhiyarDatabase({ environment: "test", googleSubject: "background-flush", datasetGeneration: "one" });
    await applyBootstrap(db, { cursor: 1, datasetGeneration: "one", records: {} }, { environment: "test", subject: "background-flush" });
    const result = await flushOutboxInBackground(db, { send: async () => ({ cursor: 2, datasetGeneration: "one", change: { operation: "UPSERT" as const, entityType: "events" as const, entityId: "event-1", payload: { id: "event-1", time: "06:30", title: "Canonical", client: "Fictional", location: "Venue", lifecycleStatus: "CONFIRMED", readinessStatus: "READY" } } }) });
    expect(result.status).toBe("FLUSHED");
  });

  it("applies related canonical changes returned with a mutation", async () => {
    db = new VadhiyarDatabase({ environment: "test", googleSubject: "background-related", datasetGeneration: "one" });
    await applyBootstrap(db, { cursor: 1, datasetGeneration: "one", records: {} }, { environment: "test", subject: "background-related" });
    await enqueueMutation(db, { requestId: "related-mutation", entityType: "events", entityId: "event-1", operation: "UPDATE", baseVersion: 1, payload: { title: "Local fictional update" } });
    const result = await flushOutboxInBackground(db, { send: async () => ({
      cursor: 3, datasetGeneration: "one",
      change: { operation: "UPSERT" as const, entityType: "events" as const, entityId: "event-1", payload: { id: "event-1", title: "Canonical", client: "Fictional", location: "Venue", lifecycleStatus: "CONFIRMED", readinessStatus: "AT_RISK" } },
      changes: [
        { operation: "UPSERT" as const, entityType: "detectedConflicts" as const, entityId: "conflict-1", payload: { id: "conflict-1", eventId: "event-1", conflictType: "TIME_BUFFER", severity: "WARNING", reasonCode: "TIME_BUFFER", reason: "Fictional risk", suggestedAction: "Review", status: "OPEN", version: 1 } },
        { operation: "UPSERT" as const, entityType: "events" as const, entityId: "event-1", payload: { id: "event-1", title: "Canonical", client: "Fictional", location: "Venue", lifecycleStatus: "CONFIRMED", readinessStatus: "AT_RISK" } },
      ],
    }) });
    expect(result.status).toBe("FLUSHED");
    expect(await db.detectedConflicts.get("conflict-1")).toMatchObject({ eventId: "event-1" });
    expect((await db.syncState.get("current"))?.cursor).toBe(3);
  });
});
