import { afterEach, describe, expect, it } from "vitest";
import { VadhiyarDatabase } from "../db/database";
import { applyBootstrap } from "./apply";
import { reconcileInBackground } from "./background";
import type { SyncTransport } from "./types";

const identity = { environment: "test", googleSubject: "background-user", datasetGeneration: "one" };

describe("background synchronization", () => {
  let db: VadhiyarDatabase | undefined;
  afterEach(async () => { if (db) await db.delete(); });

  it("applies a delta after cached state is already available", async () => {
    db = new VadhiyarDatabase(identity);
    await applyBootstrap(db, { cursor: 1, datasetGeneration: "one", records: { events: [{ id: "event-1", time: "06:30", title: "Cached", client: "Fictional", location: "Venue", lifecycleStatus: "CONFIRMED", readinessStatus: "READY" }] } }, { environment: "test", subject: identity.googleSubject });
    const transport: SyncTransport = { fetchBootstrap: async () => ({ cursor: 1, datasetGeneration: "one", records: {} }), fetchDelta: async () => ({ cursor: 2, datasetGeneration: "one", changes: [{ operation: "UPSERT", entityType: "events", entityId: "event-1", payload: { id: "event-1", time: "07:00", title: "Updated", client: "Fictional", location: "Venue", lifecycleStatus: "CONFIRMED", readinessStatus: "READY" } }] }) };
    const result = await reconcileInBackground(db, transport);
    expect(result.status).toBe("SYNCED");
    expect((await db.events.get("event-1"))?.title).toBe("Updated");
  });

  it("keeps cached data and reports failure when the background request fails", async () => {
    db = new VadhiyarDatabase(identity);
    await applyBootstrap(db, { cursor: 1, datasetGeneration: "one", records: { events: [{ id: "event-1", time: "06:30", title: "Cached", client: "Fictional", location: "Venue", lifecycleStatus: "CONFIRMED", readinessStatus: "READY" }] } }, { environment: "test", subject: identity.googleSubject });
    const result = await reconcileInBackground(db, { fetchBootstrap: async () => ({ cursor: 1, datasetGeneration: "one", records: {} }), fetchDelta: async () => { throw new Error("offline"); } });
    expect(result.status).toBe("FAILED");
    expect((await db.events.get("event-1"))?.title).toBe("Cached");
  });
});
