import { describe, expect, it } from "vitest";
import { buildSuggestedActions, enrichEventClientLabels, isActionableConflict, isAttentionTask } from "./presentations";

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

  it("keeps resolved and dismissed risks out of active attention", () => {
    expect(isActionableConflict({ status: "OPEN" })).toBe(true);
    expect(isActionableConflict({ status: "ACKNOWLEDGED" })).toBe(true);
    expect(isActionableConflict({ status: "RESOLVED" })).toBe(false);
    expect(isActionableConflict({ status: "DISMISSED" })).toBe(false);
    const actions = buildSuggestedActions({
      events: [], tasks: [], conflicts: [
        { id: "resolved", eventId: "event-1", conflictType: "TIME_BUFFER", severity: "WARNING", reasonCode: "TIME_BUFFER", reason: "Resolved fictional risk", suggestedAction: "No action", status: "RESOLVED", version: 1 },
        { id: "open", eventId: "event-1", conflictType: "TIME_BUFFER", severity: "WARNING", reasonCode: "TIME_BUFFER", reason: "Open fictional risk", suggestedAction: "Review schedule", status: "OPEN", version: 1 },
      ], series: [], intakeRequests: [], calendarQueue: [], outboxNeedsReview: 0,
    });
    expect(actions.map((action) => action.id)).toEqual(["conflict-open"]);
  });

  it("creates read-only next-action links without mutation payloads", () => {
    const actions = buildSuggestedActions({
      events: [{ id: "event-1", time: "06:30", title: "Fictional ceremony", client: "Fictional family", location: "Fictional venue", lifecycleStatus: "CONFIRMED", readinessStatus: "AT_RISK", reason: "Fictional confirmation is pending.", version: 1 }],
      tasks: [], conflicts: [], series: [], intakeRequests: [], calendarQueue: [], outboxNeedsReview: 0,
    });
    expect(actions).toEqual([{ id: "event-readiness-event-1", label: "Review Fictional ceremony", reason: "Fictional confirmation is pending.", href: "/events/event-1" }]);
  });
});
