import test from "node:test";
import assert from "node:assert/strict";
import { DEFAULT_VAKYA_PROFILE, loadVakyaRuntime, normalizeVakyaDay, validateVakyaRows } from "./vakya_adapter.mjs";

test("uses Thanjavur, India as the default Vakya location profile", () => {
  assert.deepEqual(DEFAULT_VAKYA_PROFILE, {
    id: "vakya-thanjavur",
    name: "Thanjavur, Tamil Nadu, India",
    timezone: "Asia/Kolkata",
    latitude: 10.786999,
    longitude: 79.137825,
  });
});

test("normalizes a Vakya day into a provenance-bearing PanchangamDate row", () => {
  const row = normalizeVakyaDay({
    date: "2027-07-18",
    timezone: "Asia/Kolkata",
    sourceLabel: "Vakya Panchangam",
    sourceVersion: "v24.12.0",
    sourceRevision: "fictional-revision",
    locationProfileId: "fictional-bengaluru-vakya",
    sourceDay: {
      date: "2027-07-18",
      location: { name: "Fictional Bengaluru", tz: "Asia/Kolkata" },
      sunrise: "06:02",
      sunset: "18:48",
      engine: "v017",
      engineLabel: "v0.17 Source-audited native",
      anga: {
        tithi: { atSunrise: "Śukla Pañcamī" },
        nakshatra: { atSunrise: "Rohiṇī" },
      },
    },
  });

  assert.deepEqual(row, {
    PanchangamDateID: "vakya-v24.12.0-fictional-bengaluru-vakya-2027-07-18",
    GregorianDate: "2027-07-18",
    Timezone: "Asia/Kolkata",
    PanchangamProfileID: "fictional-bengaluru-vakya",
    CalendarTradition: "VAKYA",
    Masa: "",
    Paksha: "SHUKLA",
    Tithi: "SHUKLA_PANCHAMI",
    Nakshatra: "ROHINI",
    IsAmavasya: false,
    SourceLabel: "Vakya Panchangam",
    SourceVersion: "v24.12.0",
    SourceRevision: "fictional-revision",
    SunriseLocal: "06:02",
    SunsetLocal: "18:48",
    Verified: false,
    ImportedAt: "",
    RecordState: "INCOMPLETE",
    Version: 1,
    CreatedAt: "",
    CreatedBy: "vakya-adapter",
    UpdatedAt: "",
    UpdatedBy: "vakya-adapter",
    DeletedAt: "",
    provenance: {
      engine: "v017",
      engineLabel: "v0.17 Source-audited native",
      sourceRevision: "fictional-revision",
      locationProfileId: "fictional-bengaluru-vakya",
      matchingBasis: "TITHI_AND_NAKSHATRA_AT_SUNRISE",
      sunriseLocal: "06:02",
      sunsetLocal: "18:48",
    },
  });
});

test("marks Amavasya without inventing a different Gregorian date", () => {
  const row = normalizeVakyaDay({
    date: "2027-01-07",
    timezone: "Asia/Kolkata",
    sourceLabel: "Vakya Panchangam",
    sourceVersion: "v24.12.0",
    sourceRevision: "fictional-revision",
    locationProfileId: "fictional-thanjavur-vakya",
    sourceDay: {
      date: "2027-01-07",
      location: { name: "Fictional Thanjavur", tz: "Asia/Kolkata" },
      sunrise: "06:31",
      sunset: "18:02",
      engine: "v017",
      engineLabel: "v0.17 Source-audited native",
      anga: {
        tithi: { atSunrise: "Amāvāsyā" },
        nakshatra: { atSunrise: "Puṣya" },
      },
    },
  });

  assert.equal(row.GregorianDate, "2027-01-07");
  assert.equal(row.Tithi, "AMAVASYA");
  assert.equal(row.IsAmavasya, true);
});

test("preserves the Vakya protected transition regressions when the source is available", { skip: !process.env.VAKYA_PANCHANGAM_ROOT }, () => {
  const vakya = loadVakyaRuntime(process.env.VAKYA_PANCHANGAM_ROOT);
  const day = vakya.Engines.V017.rawDay("2025-07-07");
  assert.equal(day.anga.tithi.transitions[0].time, "00:01");
  assert.equal(day.anga.tithi.transitions[0].dayOffset, 1);
  assert.equal(day.anga.nakshatra.transitions[0].time, "02:29");
  assert.equal(day.anga.nakshatra.transitions[0].dayOffset, 1);
  assert.equal(vakya.Engines.V017.rawDay("2027-04-14").ravi.next.time, "14:55");
});

test("rejects duplicate dates and incomplete provenance before import", () => {
  const row = {
    PanchangamDateID: "vakya-v24-fictional-2027-07-18",
    GregorianDate: "2027-07-18",
    Timezone: "Asia/Kolkata",
    PanchangamProfileID: "vakya-thanjavur",
    CalendarTradition: "VAKYA",
    SourceLabel: "Vakya Panchangam",
    SourceVersion: "v24.12.0",
    SourceRevision: "fictional-revision",
    Verified: false,
  };
  assert.deepEqual(validateVakyaRows([row]), { valid: true, errors: [], dates: ["2027-07-18"] });
  assert.equal(validateVakyaRows([row, { ...row, PanchangamDateID: "duplicate" }]).valid, false);
  assert.equal(validateVakyaRows([{ ...row, SourceVersion: "" }]).valid, false);
});
