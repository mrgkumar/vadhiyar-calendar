import { describe, expect, it } from "vitest";
import { KARANA_SEQUENCE, karanaPosition, parseBoundaryAudit, rituIndexFromLabel, sectorPath, selectedIndexAt, solarMonthIndex, timelineIntervals, wheelPoint } from "./panchangamVisualization";

describe("panchangam visualization adapter", () => {
  it("keeps fixed wheel geometry centered at 180,180", () => {
    expect(wheelPoint(100, 0)).toEqual([180, 80]);
    expect(wheelPoint(100, 90)[0]).toBeCloseTo(280);
    expect(sectorPath(173, 121, 0, 30)).toMatch(/^M180 7 /);
  });

  it("represents the traditional 60-position Karaṇa sequence", () => {
    expect(KARANA_SEQUENCE).toHaveLength(60);
    expect(KARANA_SEQUENCE[0]).toBe("KIMSTUGHNA");
    expect(KARANA_SEQUENCE.slice(1, 57).every((name) => ["BAVA", "BALAVA", "KAULAVA", "TAITILA", "GARA", "VANIJA", "VISTI"].includes(name))).toBe(true);
    expect(KARANA_SEQUENCE.slice(57)).toEqual(["SAKUNI", "CATUSPADA", "NAGA"]);
    expect(karanaPosition(1, 1)).toBe(0);
    expect(karanaPosition(30, 2)).toBe(59);
  });

  it("maps the imported Mārgaḻi and Hemanta Sankalpam values to Dhanus and Hemanta", () => {
    expect(solarMonthIndex("Mārgaḻi")).toBe(8);
    expect(solarMonthIndex("மார்கழி")).toBe(8);
    expect(rituIndexFromLabel("ஹேமந்த-ருதௌ")).toBe(4);
  });

  it("uses half-open transition boundaries and applies simultaneous changes", () => {
    const track = { initialIndex: 4, events: [{ at: 100, index: 5 }, { at: 100, index: 6 }] };
    expect(selectedIndexAt(0, 200, track, 99)).toBe(4);
    expect(selectedIndexAt(0, 200, track, 100)).toBe(6);
  });

  it("keeps multiple transitions and the next-sunrise endpoint in one window", () => {
    const intervals = timelineIntervals(0, 150, { initialIndex: 1, events: [{ at: 30, index: 2 }, { at: 90, index: 3 }] });
    expect(intervals).toEqual([{ start: 0, end: 30, index: 1 }, { start: 30, end: 90, index: 2 }, { start: 90, end: 150, index: 3 }]);
  });

  it("does not crash when source audit JSON is malformed", () => {
    expect(parseBoundaryAudit("not-json")).toEqual({});
    expect(parseBoundaryAudit('{"yogaEndLocal":"2026-12-20T02:38"}')).toEqual({ yogaEndLocal: "2026-12-20T02:38" });
  });
});
