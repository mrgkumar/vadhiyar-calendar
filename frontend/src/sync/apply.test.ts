import { afterEach, describe, expect, it } from "vitest";
import { VadhiyarDatabase } from "../db/database";
import { applyBootstrap, applyDelta, CursorResetRequired, StaleDeltaPage } from "./apply";

const identity = { environment: "test", googleSubject: "sync-user", datasetGeneration: "one" };

function database() { return new VadhiyarDatabase(identity); }

describe("atomic cache synchronization", () => {
  let db: VadhiyarDatabase | undefined;
  afterEach(async () => { if (db) await db.delete(); });

  it("bootstraps records and cursor atomically", async () => {
    db = database();
    await applyBootstrap(db, { cursor: 4, datasetGeneration: "one", records: { events: [{ id: "event-1", time: "06:30", title: "Fictional Ceremony", client: "Fictional Family", location: "Fictional Venue", lifecycleStatus: "CONFIRMED", readinessStatus: "READY", version: 1 }] } }, { environment: "test", subject: "sync-user" });
    expect((await db.events.get("event-1"))?.title).toBe("Fictional Ceremony");
    expect((await db.syncState.get("current"))?.cursor).toBe(4);
  });

  it("applies UPSERT, DELETE, and REVOKE before advancing cursor", async () => {
    db = database();
    await applyBootstrap(db, { cursor: 1, datasetGeneration: "one", records: { events: [{ id: "event-1", time: "06:30", title: "Old", client: "Fictional", location: "Venue", lifecycleStatus: "CONFIRMED", readinessStatus: "READY", version: 1 }] } }, { environment: "test", subject: "sync-user" });
    await applyDelta(db, { cursor: 4, datasetGeneration: "one", changes: [
      { operation: "UPSERT", entityType: "events", entityId: "event-1", payload: { id: "event-1", time: "07:00", title: "Updated", client: "Fictional", location: "Venue", lifecycleStatus: "CONFIRMED", readinessStatus: "READY" } },
      { operation: "UPSERT", entityType: "events", entityId: "event-2", payload: { id: "event-2", time: "08:00", title: "Second", client: "Fictional", location: "Venue", lifecycleStatus: "CONFIRMED", readinessStatus: "READY" } },
      { operation: "DELETE", entityType: "events", entityId: "event-2" },
      { operation: "REVOKE", entityType: "events", entityId: "event-1" },
    ] });
    expect(await db.events.count()).toBe(0);
    expect((await db.syncState.get("current"))?.cursor).toBe(4);
  });

  it("does not advance cursor when a delta transaction fails", async () => {
    db = database();
    await applyBootstrap(db, { cursor: 5, datasetGeneration: "one", records: {} }, { environment: "test", subject: "sync-user" });
    await expect(applyDelta(db, { cursor: 6, datasetGeneration: "one", changes: [{ operation: "UPSERT", entityType: "events", entityId: "bad", payload: "invalid" }] })).rejects.toThrow("invalid UPSERT payload");
    expect((await db.syncState.get("current"))?.cursor).toBe(5);
    expect(await db.events.count()).toBe(0);
  });

  it("rejects a delta from another dataset generation without changing identity or cursor", async () => {
    db = database();
    await applyBootstrap(db, { cursor: 5, datasetGeneration: "one", records: {} }, { environment: "test", subject: "sync-user" });
    await expect(applyDelta(db, { cursor: 6, datasetGeneration: "two", changes: [] })).rejects.toBeInstanceOf(CursorResetRequired);
    const state = await db.syncState.get("current");
    expect(state).toMatchObject({ cursor: 5, environment: "test", subject: "sync-user", datasetGeneration: "one" });
  });

  it("rejects a delayed older delta without changing records or cursor", async () => {
    db = database();
    await applyBootstrap(db, { cursor: 5, datasetGeneration: "one", records: { events: [{ id: "event-1", time: "06:30", title: "Current", client: "Fictional", location: "Venue", lifecycleStatus: "CONFIRMED", readinessStatus: "READY", version: 2 }] } }, { environment: "test", subject: "sync-user" });
    await expect(applyDelta(db, { cursor: 4, datasetGeneration: "one", changes: [{ operation: "UPSERT", entityType: "events", entityId: "event-1", payload: { id: "event-1", title: "Stale", version: 1 } }] })).rejects.toBeInstanceOf(StaleDeltaPage);
    expect((await db.events.get("event-1"))?.title).toBe("Current");
    expect((await db.syncState.get("current"))?.cursor).toBe(5);
  });

  it("ignores stale per-record changes while advancing the page cursor", async () => {
    db = database();
    await applyBootstrap(db, { cursor: 5, datasetGeneration: "one", records: { events: [{ id: "event-1", time: "06:30", title: "Current", client: "Fictional", location: "Venue", lifecycleStatus: "CONFIRMED", readinessStatus: "READY", version: 4 }] } }, { environment: "test", subject: "sync-user" });
    await applyDelta(db, { cursor: 9, datasetGeneration: "one", changes: [
      { operation: "UPSERT", entityType: "events", entityId: "event-1", recordVersion: 3, payload: { id: "event-1", title: "Stale", version: 3 } },
      { operation: "DELETE", entityType: "events", entityId: "event-1", recordVersion: 3 },
    ] });
    expect((await db.events.get("event-1"))?.title).toBe("Current");
    expect((await db.events.get("event-1"))?.version).toBe(4);
    expect((await db.syncState.get("current"))?.cursor).toBe(9);
  });

  it("does not mutate cache for a reset-required page", async () => {
    db = database();
    await applyBootstrap(db, { cursor: 5, datasetGeneration: "one", records: {} }, { environment: "test", subject: "sync-user" });
    await expect(applyDelta(db, { cursor: 0, datasetGeneration: "one", resetRequired: true, changes: [] })).rejects.toBeInstanceOf(CursorResetRequired);
    expect((await db.syncState.get("current"))?.cursor).toBe(5);
  });
});
