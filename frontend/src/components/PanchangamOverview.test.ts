import { describe, expect, it } from "vitest";
import { sankalpamPreview } from "./PanchangamOverview";
import type { PanchangamDateRecord } from "../db/database";

describe("Sankalpam terminology", () => {
  it("uses traditional Sanskrit-derived vara and day names in Tamil recitation", () => {
    const row = {
      gregorianDate: "2026-12-20",
      tamilMasa: "Mārgaḻi",
      masa: "Mārgaśīrṣa",
      paksha: "SHUKLA",
      vara: "SUNDAY",
      tithi: "SHUKLA_EKADASHI",
      tithiEndLocal: "2026-12-20T16:07:00+05:30",
      nakshatra: "ASVINI",
      nakshatraEndLocal: "2026-12-20T11:20:00+05:30",
      yoga: "SIVA",
      karana: "VISTI",
      boundaryAuditJSON: JSON.stringify({ yogaEndLocal: "2026-12-21T02:38:00+05:30", karanaEndLocal: "2026-12-20T16:07:00+05:30" }),
    } as PanchangamDateRecord;

    const text = sankalpamPreview(row, "SHUKLA_DVADASHI", "BHARANI", "SIDDHA", "BAVA").map((part) => part.text).join("");

    expect(text).toContain("பராபவ நாம ஸம்வத்ஸரே");
    expect(text).toContain("தக்ஷிணாயனே");
    expect(text).toContain("ஹேமந்த-ருதௌ");
    expect(text).toContain("தனுர்-மாஸே");
    expect(text).toContain("ஏகாதஶ்யாம்-(16:07)");
    expect(text).toContain("அடுத்த திதி: த்வாதஶ்யாம்");
    expect(text).toContain("பானு வாஸர-யுக்தாயாம்");
    expect(text).toContain("அஶ்விநீ (11:20) நக்ஷத்ர யுக்தாயாம்");
    expect(text).toContain("அடுத்த நக்ஷத்ரம்: பரணீ");
    expect(text).toContain("சிவம்(02:38) யோக யுக்தாயாம்");
    expect(text).toContain("அடுத்த யோகம்: ஸித்தம்");
    expect(text).toContain("விஷ்டி(16:07) கரண யுக்தாயாம்");
    expect(text).toContain("அடுத்த கரணம்: பவ");
  });
});
