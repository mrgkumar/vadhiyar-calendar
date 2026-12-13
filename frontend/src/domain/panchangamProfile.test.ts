import { describe, expect, it } from "vitest";
import { DEFAULT_PANCHANGAM_PROFILE, parsePanchangamProfile } from "./panchangamProfile";

describe("Panchangam profiles", () => {
  it("defines Thanjavur Vakya as the default profile", () => {
    expect(DEFAULT_PANCHANGAM_PROFILE).toMatchObject({
      id: "vakya-thanjavur",
      name: "Thanjavur, Tamil Nadu, India",
      tradition: "VAKYA",
      timezone: "Asia/Kolkata",
      latitude: 10.786999,
      longitude: 79.137825,
    });
  });

  it("rejects unsupported tradition or invalid coordinates", () => {
    expect(() => parsePanchangamProfile({ ...DEFAULT_PANCHANGAM_PROFILE, tradition: "ASTRONOMICAL" })).toThrow();
    expect(() => parsePanchangamProfile({ ...DEFAULT_PANCHANGAM_PROFILE, latitude: 92 })).toThrow();
  });
});
