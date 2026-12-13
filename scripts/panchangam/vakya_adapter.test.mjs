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
    previousSourceDay: {
      date: "2027-07-17",
      anga: {
        tithi: { transitions: [{ time: "20:07", dayOffset: 0 }] },
        nakshatra: { transitions: [{ time: "10:21", dayOffset: 0 }] },
      },
    },
    nextSourceDay: { date: "2027-07-19", sunrise: "06:03", anga: { tithi: { transitions: [] }, nakshatra: { transitions: [] } } },
    sourceDay: {
      date: "2027-07-18",
      location: { name: "Fictional Bengaluru", tz: "Asia/Kolkata", utcOffset: "+05:30" },
      sunrise: "06:02",
      sunset: "18:48",
      engine: "v017",
      engineLabel: "v0.17 Source-audited native",
      anga: {
        tithi: { atSunrise: "Śukla Pañcamī", transitions: [{ time: "21:58", dayOffset: 0 }] },
        nakshatra: { atSunrise: "Rohiṇī", transitions: [{ time: "12:46", dayOffset: 0 }] },
        yoga: { atSunrise: "Vaidhṛti" },
        karana: { atSunrise: "Viṣṭi" },
      },
      solarWindows: {
        rahuKala: { startLocal: "16:21", endLocal: "17:56", source: "solar-period-rules", evidenceStatus: "SOURCE_AUDITED" },
        yamagandam: { startLocal: "11:40", endLocal: "13:15", source: "solar-period-rules", evidenceStatus: "SOURCE_AUDITED" },
        gulika: { startLocal: "14:00", endLocal: "15:35", source: "solar-period-rules", evidenceStatus: "SOURCE_AUDITED_ARITHMETIC_CONTEXTUAL" },
        durmuhurtham: { startLocal: "08:00", endLocal: "09:00", source: "fictional-profile-rule", evidenceStatus: "SOURCE_AUDITED", profileId: "fictional-bengaluru-vakya", profileSpecific: true, explanation: "Fictional profile-specific avoidance window." },
        varjyam: { startLocal: "10:00", endLocal: "11:00", source: "fictional-profile-rule", evidenceStatus: "SOURCE_AUDITED", profileId: "fictional-bengaluru-vakya", profileSpecific: true },
        abhijit: { startLocal: "12:00", endLocal: "12:30", source: "fictional-profile-rule", evidenceStatus: "SOURCE_AUDITED", profileId: "fictional-bengaluru-vakya", profileSpecific: true },
      },
    },
  });

  assert.deepEqual(row, {
    PanchangamDateID: "vakya-v24.12.0-fictional-bengaluru-vakya-2027-07-18",
    GregorianDate: "2027-07-18",
    Timezone: "Asia/Kolkata",
    PanchangamProfileID: "fictional-bengaluru-vakya",
    CalendarTradition: "VAKYA",
    Vara: "SUNDAY",
    Masa: "",
    Paksha: "SHUKLA",
    Tithi: "SHUKLA_PANCHAMI",
    Nakshatra: "ROHINI",
    TithiStartLocal: "2027-07-17T20:07:00+05:30",
    TithiEndLocal: "2027-07-18T21:58:00+05:30",
    NakshatraStartLocal: "2027-07-17T10:21:00+05:30",
    NakshatraEndLocal: "2027-07-18T12:46:00+05:30",
    Yoga: "VAIDHRTI",
    Karana: "VISTI",
    IsAmavasya: false,
    SourceLabel: "Vakya Panchangam",
    SourceVersion: "v24.12.0",
    SourceRevision: "fictional-revision",
    SunriseLocal: "06:02",
    SunsetLocal: "18:48",
    PanchangamDayStartLocal: "2027-07-18T06:02:00+05:30",
    PanchangamDayEndLocal: "2027-07-19T06:03:00+05:30",
    SourceWarningJSON: "[]",
    BoundaryAuditJSON: "{\"basis\":\"SOURCE_TRANSITIONS\",\"engine\":\"v017\",\"previousDate\":\"2027-07-17\",\"nextDate\":\"2027-07-19\"}",
    RahuKalamJSON: "{\"startLocal\":\"16:21\",\"endLocal\":\"17:56\",\"source\":\"solar-period-rules\",\"evidenceStatus\":\"SOURCE_AUDITED\"}",
    YamagandamJSON: "{\"startLocal\":\"11:40\",\"endLocal\":\"13:15\",\"source\":\"solar-period-rules\",\"evidenceStatus\":\"SOURCE_AUDITED\"}",
    GulikaKalamJSON: "{\"startLocal\":\"14:00\",\"endLocal\":\"15:35\",\"source\":\"solar-period-rules\",\"evidenceStatus\":\"SOURCE_AUDITED_ARITHMETIC_CONTEXTUAL\"}",
    DurmuhurthamJSON: "{\"startLocal\":\"08:00\",\"endLocal\":\"09:00\",\"source\":\"fictional-profile-rule\",\"evidenceStatus\":\"SOURCE_AUDITED\",\"profileId\":\"fictional-bengaluru-vakya\",\"profileSpecific\":true,\"explanation\":\"Fictional profile-specific avoidance window.\"}",
    VarjyamJSON: "{\"startLocal\":\"10:00\",\"endLocal\":\"11:00\",\"source\":\"fictional-profile-rule\",\"evidenceStatus\":\"SOURCE_AUDITED\",\"profileId\":\"fictional-bengaluru-vakya\",\"profileSpecific\":true,\"explanation\":\"Profile-provided window; not a universal auspiciousness claim.\"}",
    AbhijitJSON: "{\"startLocal\":\"12:00\",\"endLocal\":\"12:30\",\"source\":\"fictional-profile-rule\",\"evidenceStatus\":\"SOURCE_AUDITED\",\"profileId\":\"fictional-bengaluru-vakya\",\"profileSpecific\":true,\"explanation\":\"Profile-provided window; not a universal auspiciousness claim.\"}",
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

test("does not promote unscoped favorable windows into the normalized source row", () => {
  const row = normalizeVakyaDay({
    date: "2027-07-18", timezone: "Asia/Kolkata", sourceLabel: "Fictional source", sourceVersion: "v1",
    sourceRevision: "fictional-revision", locationProfileId: "vakya-thanjavur",
    sourceDay: { anga: { tithi: { atSunrise: "Amavasya" }, nakshatra: { atSunrise: "Rohini" } }, solarWindows: {
      abhijit: { startLocal: "12:00", endLocal: "12:30", source: "unscoped-rule" },
    } },
  });
  assert.equal(row.AbhijitJSON, "{}");
});
