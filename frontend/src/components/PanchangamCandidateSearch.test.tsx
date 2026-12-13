import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { PanchangamCandidateSearch } from "./PanchangamCandidateSearch";

describe("Panchangam candidate search", () => {
  it("shows a source-explained non-authoritative suggestion", async () => {
    const requester = vi.fn(async () => ({
      candidates: [{ observanceDate: "2027-07-18", status: "SUGGESTED" as const, ritualType: "AMAVASYA_TARPANAM", timeWindowStartLocal: "06:03", timeWindowEndLocal: "18:36", reasonCodes: ["TITHI_MATCH", "AMAVASYA_MATCH"], explanation: "Curated source matches AMAVASYA.", warnings: [], panchangamProfileId: "vakya-thanjavur", calendarTradition: "VAKYA", sourceLabel: "Vakya Panchangam", sourceVersion: "v24.12.0", sourceRevision: "fictional-revision", requiresExplicitAcceptance: true as const }], unresolvedReasonCodes: [], unresolvedExplanation: "",
    }));
    render(<PanchangamCandidateSearch apiOrigin="https://api.example.test" requester={requester} />);
    fireEvent.change(screen.getByLabelText("Candidate requested start"), { target: { value: "2027-07-18" } });
    fireEvent.change(screen.getByLabelText("Candidate requested end"), { target: { value: "2027-07-20" } });
    fireEvent.click(screen.getByRole("button", { name: "Find candidate dates" }));
    expect(await screen.findByText(/2027-07-18 · SUGGESTED/)).toBeInTheDocument();
    expect(screen.getByText(/Explicit acceptance required before scheduling/)).toBeInTheDocument();
    expect(requester).toHaveBeenCalled();
  });
});
