import { describe, expect, it, vi } from "vitest";
import { previewSeriesReconciliation } from "./series";

describe("series reconciliation API", () => {
  it("parses a read-only preview without treating it as a mutation", async () => {
    const fetcher = vi.fn().mockResolvedValue(new Response(JSON.stringify({
      series_id: "fictional-series", current_version: 3, fingerprint: "a".repeat(64), additions: ["fictional-series|2026-10-08"],
      removals: ["fictional-series|2026-09-08"], preserved_overrides: [], health_status: "HEALTHY", health_reason: "Generated through October 2026.", requires_approval: true,
    }), { status: 200, headers: { "Content-Type": "application/json" } }));
    const result = await previewSeriesReconciliation("https://api.example.test", "fictional-series", { endDate: "2026-10-31" }, fetcher);
    expect(result.removals).toHaveLength(1);
    expect(fetcher).toHaveBeenCalledWith(expect.stringContaining("reconciliation-preview"), expect.objectContaining({ method: "POST" }));
  });
});
