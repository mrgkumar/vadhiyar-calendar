import { describe, expect, it, vi } from "vitest";
import { recordOutreachLaunch } from "./outreach";

describe("recordOutreachLaunch", () => {
  it("records a launch with CSRF and idempotency headers without claiming delivery", async () => {
    Object.defineProperty(document, "cookie", { configurable: true, value: "vadhiyar_csrf=fictional-csrf" });
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({ outreach_id: "fictional-outreach" }), { status: 201 }));
    await recordOutreachLaunch("https://api.example.test", { entityType: "EVENT", entityId: "fictional-event", channel: "WHATSAPP", context: { surface: "event-detail" } }, fetcher);
    expect(fetcher).toHaveBeenCalledWith("https://api.example.test/api/v1/outreach", expect.objectContaining({ method: "POST", credentials: "include", headers: expect.objectContaining({ "X-CSRF-Token": "fictional-csrf", "Idempotency-Key": expect.any(String) }), body: JSON.stringify({ entityType: "EVENT", entityId: "fictional-event", channel: "WHATSAPP", context: { surface: "event-detail" } }) }));
  });

  it("fails closed before network access without a CSRF cookie", async () => {
    Object.defineProperty(document, "cookie", { configurable: true, value: "" });
    const fetcher = vi.fn<typeof fetch>();
    await expect(recordOutreachLaunch("https://api.example.test", { entityType: "EVENT", entityId: "fictional-event", channel: "PHONE" }, fetcher)).rejects.toThrow("CSRF_TOKEN_MISSING");
    expect(fetcher).not.toHaveBeenCalled();
  });
});
