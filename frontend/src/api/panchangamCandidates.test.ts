import { describe, expect, it, vi } from "vitest";
import { findPanchangamCandidates } from "./panchangamCandidates";

describe("Panchangam candidate API", () => {
  it("requests read-only candidate suggestions and preserves source explanations", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      candidates: [{
        observanceDate: "2027-07-18", status: "SUGGESTED", ritualType: "AMAVASYA_TARPANAM",
        timeWindowStartLocal: "06:03", timeWindowEndLocal: "18:36",
        reasonCodes: ["TITHI_MATCH", "AMAVASYA_MATCH"], explanation: "Curated source match.", warnings: [],
        panchangamProfileId: "vakya-thanjavur", calendarTradition: "VAKYA", sourceLabel: "Vakya Panchangam",
        sourceVersion: "v24.12.0", sourceRevision: "fictional-revision", requiresExplicitAcceptance: true,
      }], unresolvedReasonCodes: [], unresolvedExplanation: "",
    })));
    const result = await findPanchangamCandidates("https://api.example.test", {
      ritualType: "AMAVASYA_TARPANAM", requestedStart: "2027-07-18", requestedEnd: "2027-07-20", panchangamProfileId: "vakya-thanjavur", requiredTithi: "AMAVASYA",
    }, fetcher);
    expect(result.candidates[0]).toMatchObject({ observanceDate: "2027-07-18", reasonCodes: ["TITHI_MATCH", "AMAVASYA_MATCH"], requiresExplicitAcceptance: true });
    expect(fetcher).toHaveBeenCalledWith("https://api.example.test/api/v1/panchangam/candidates", expect.objectContaining({ method: "POST", body: expect.stringContaining('"requiredTithi":"AMAVASYA"') }));
  });
});
