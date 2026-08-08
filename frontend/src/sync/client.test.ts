import { afterEach, describe, expect, it } from "vitest";
import { VadhiyarDatabase } from "../db/database";
import { SyncClient } from "./client";

describe("SyncClient", () => {
  let db: VadhiyarDatabase | undefined;
  afterEach(async () => { if (db) await db.delete(); });

  it("treats a delayed stale page as already reconciled", async () => {
    db = new VadhiyarDatabase({ environment: "test", googleSubject: "client-user", datasetGeneration: "one" });
    await db.syncState.put({ id: "current", cursor: 5, environment: "test", subject: "client-user", datasetGeneration: "one" });
    const client = new SyncClient(db, {
      fetchBootstrap: async () => ({ cursor: 5, datasetGeneration: "one", records: {} }),
      fetchDelta: async () => ({ cursor: 4, datasetGeneration: "one", changes: [{ operation: "UPSERT" as const, entityType: "events" as const, entityId: "stale", payload: { id: "stale" } }] }),
    });

    await expect(client.reconcile()).resolves.toEqual({ resetRequired: false, cursor: 5 });
    expect(await db.events.get("stale")).toBeUndefined();
  });
});
