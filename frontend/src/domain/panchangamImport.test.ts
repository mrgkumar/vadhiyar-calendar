import { describe, expect, it } from "vitest";
import { parsePanchangamRows } from "./panchangamImport";

describe("Panchangam import validation", () => {
  it("accepts adapter-shaped source rows", () => {
    expect(parsePanchangamRows(JSON.stringify([{
      PanchangamDateID: "vakya-v24-fictional-2027-07-18",
      GregorianDate: "2027-07-18",
      Timezone: "Asia/Kolkata",
      SourceLabel: "Vakya Panchangam",
      SourceVersion: "v24.12.0",
      Verified: false,
    }]))).toHaveLength(1);
  });

  it("rejects malformed rows before an API request", () => {
    expect(() => parsePanchangamRows("[{\"GregorianDate\":\"2027-07-18\"}]")).toThrow("SourceLabel");
    expect(() => parsePanchangamRows("{}" )).toThrow("JSON array");
  });
});
