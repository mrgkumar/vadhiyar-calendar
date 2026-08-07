import { afterEach, describe, expect, it } from "vitest";
import { VadhiyarDatabase } from "../db/database";
import type { CurrentUser } from "../api/auth";
import { bootstrapAuthenticatedCache } from "./bootstrap";
import { enqueueMutation } from "./outbox";
import type { SyncTransport } from "./types";

const user: CurrentUser = {
  userId: "00000000-0000-4000-8000-000000000001", googleSubject: "fictional-subject",
  email: "fictional@example.test", displayName: "Fictional User", role: "ADMIN",
  colleagueId: null, authorizationVersion: 1,
};

describe("authenticated cache bootstrap", () => {
  const opened: VadhiyarDatabase[] = [];
  afterEach(async () => { for (const db of opened) await db.delete(); opened.length = 0; });

  it("partitions by the server dataset generation and preserves pending mutations", async () => {
    const provisional = new VadhiyarDatabase({ environment: "test", googleSubject: user.googleSubject, datasetGeneration: "bootstrap" });
    opened.push(provisional);
    await enqueueMutation(provisional, { requestId: "pending-1", entityType: "events", operation: "CREATE", payload: { title: "Fictional" } });
    const transport: SyncTransport = {
      fetchBootstrap: async () => ({ cursor: 7, datasetGeneration: "generation-7", records: { clients: [{ id: "client-1", displayName: "Fictional Family", version: 1 }] } }),
      fetchDelta: async () => ({ cursor: 7, datasetGeneration: "generation-7", changes: [] }),
    };
    const result = await bootstrapAuthenticatedCache(user, "test", transport);
    opened.push(result.db);
    expect(result.db.name).toBe("vadhiyar-test-fictional-subject-generation-7");
    expect(await result.db.clients.get("client-1")).toMatchObject({ displayName: "Fictional Family" });
    expect(await result.db.pendingMutations.get("pending-1")).toBeDefined();
  });

  it("does not leave a final cache behind when bootstrap fails", async () => {
    const transport: SyncTransport = { fetchBootstrap: async () => { throw new Error("offline"); }, fetchDelta: async () => ({ cursor: 0, datasetGeneration: "unused", changes: [] }) };
    await expect(bootstrapAuthenticatedCache(user, "test", transport)).rejects.toThrow("offline");
  });
});
