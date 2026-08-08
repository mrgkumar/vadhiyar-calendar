import { describe, expect, it, vi } from "vitest";
import { importPanchangam, previewSeriesReconciliation } from "./series";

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

describe("Panchangam import API", () => {
  it("sends explicit preview intent with CSRF protection", async () => {
    Object.defineProperty(document, "cookie", { configurable: true, value: "vadhiyar_csrf=fictional-csrf" });
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({ preview: true, received: 1, accepted: 1, written: 0, warnings: [] }), { status: 200 }));
    const result = await importPanchangam("https://api.example.test", [{ gregorianDate: "2026-08-15", verified: true }], false, fetcher);
    expect(result).toMatchObject({ preview: true, accepted: 1, written: 0 });
    expect(fetcher).toHaveBeenCalledWith("https://api.example.test/api/v1/panchangam/import", expect.objectContaining({ method: "POST", body: JSON.stringify({ apply: false, records: [{ gregorianDate: "2026-08-15", verified: true }] }) }));
  });
});
