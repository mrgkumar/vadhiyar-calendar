import { describe, expect, it } from "vitest";
import { enrichEventClientLabels, isAttentionTask } from "./presentations";

describe("event presentation joins", () => {
  it("uses the authorized cached client label instead of the event foreign key", () => {
    const result = enrichEventClientLabels([
      { id: "event-1", time: "06:30", title: "Fictional ceremony", client: "client-1", clientId: "client-1", location: "Fictional venue", lifecycleStatus: "CONFIRMED", readinessStatus: "READY", version: 1 },
    ], [{ id: "client-1", displayName: "Fictional Srinivasan Family", version: 1 }]);

    expect(result[0].client).toBe("Fictional Srinivasan Family");
  });

  it("keeps the server-provided label when the client is not cached", () => {
    const event = { id: "event-1", time: "06:30", title: "Fictional ceremony", client: "Fictional fallback", clientId: "missing", location: "Fictional venue", lifecycleStatus: "CONFIRMED" as const, readinessStatus: "READY" as const, version: 1 };
    expect(enrichEventClientLabels([event], [])[0]).toEqual(event);
  });

  it("only marks unfinished tasks for attention surfaces", () => {
    expect(isAttentionTask({ status: "OPEN" })).toBe(true);
    expect(isAttentionTask({ status: "WAITING" })).toBe(true);
    expect(isAttentionTask({ status: "DONE" })).toBe(false);
    expect(isAttentionTask({ status: "CANCELLED" })).toBe(false);
  });
});
