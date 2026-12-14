import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";

const MODULES = [
  "src/core/dates.js",
  "src/core/evidence-contract.js",
  "src/data/ravi.js",
  "src/engine/vakya-v017.js",
  "src/calendar/panchanga-intervals.js",
  "src/muhurta/solar-period-rules.js",
  "src/muhurta/solar-periods.js",
];

const DAY_MS = 86_400_000;

export const DEFAULT_VAKYA_PROFILE = Object.freeze({
  id: "vakya-thanjavur",
  name: "Thanjavur, Tamil Nadu, India",
  timezone: "Asia/Kolkata",
  latitude: 10.786999,
  longitude: 79.137825,
});

function canonicalToken(value) {
  const ascii = String(value ?? "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[Śś]/g, "S")
    .replace(/[Ṛṛ]/g, "R")
    .replace(/[Ṇṇ]/g, "N")
    .replace(/[Ṭṭ]/g, "T")
    .replace(/[Ḍḍ]/g, "D")
    .replace(/[Ḥḥ]/g, "H")
    .replace(/[Ṃṃ]/g, "M")
    .replace(/[Āā]/g, "A")
    .replace(/[Īī]/g, "I")
    .replace(/[Ūū]/g, "U")
    .replace(/[Ññ]/g, "N")
    .replace(/[^A-Za-z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "")
    .toUpperCase();
  return ascii
    .replace(/^SUKLA(?=_|$)/, "SHUKLA")
    .replace(/^KRSNA(?=_|$)/, "KRISHNA")
    .replace(/^PAURNIMI(?=_|$)/, "PURNIMA")
    .replace(/PANCAMI/g, "PANCHAMI")
    .replace(/TRTIYA/g, "TRITIYA")
    .replace(/CATURTHI/g, "CHATURTHI")
    .replace(/SASTHI/g, "SHASHTHI")
    .replace(/ASTAMI/g, "ASHTAMI")
    .replace(/EKADASI/g, "EKADASHI")
    .replace(/DVADASI/g, "DVADASHI")
    .replace(/TRAYODASI/g, "TRAYODASHI")
    .replace(/CATURDASI/g, "CHATURDASHI");
}

function pakshaFor(tithi) {
  if (tithi.startsWith("SHUKLA")) return "SHUKLA";
  if (tithi.startsWith("KRISHNA") || tithi === "AMAVASYA") return "KRISHNA";
  return "";
}

function dateShift(date, days) {
  const [year, month, day] = String(date).split("-").map(Number);
  const shifted = new Date(Date.UTC(year, month - 1, day + days));
  return shifted.toISOString().slice(0, 10);
}

function assertIsoDate(date, name) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date) || Number.isNaN(Date.parse(`${date}T00:00:00Z`))) {
    throw new Error(`${name} must be YYYY-MM-DD`);
  }
}

const WEEKDAYS = ["SUNDAY", "MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY"];
const TAMIL_SOLAR_MASA = ["Cittirai", "Vaikāsi", "Āni", "Ādi", "Āvaṇi", "Purattāsi", "Aippasi", "Kārttikai", "Mārgaḻi", "Tai", "Māsi", "Paṅguni"];
const SOLAR_MASA = ["Chaitra", "Vaishakha", "Jyeshtha", "Ashadha", "Shravana", "Bhadrapada", "Ashvayuja", "Kartika", "Margashirsha", "Pushya", "Magha", "Phalguna"];

function localDateTime(date, time, dayOffset = 0, utcOffset = "+05:30") {
  if (!time) return "";
  return `${dateShift(date, dayOffset)}T${time}:00${utcOffset}`;
}

function boundaryFor({ date, kind, sourceDay, previousSourceDay, nextSourceDay, utcOffset }) {
  const current = sourceDay.anga?.[kind];
  const previous = previousSourceDay?.anga?.[kind];
  const next = nextSourceDay?.anga?.[kind];
  const start = previous?.transitions?.at(-1);
  const end = current?.transitions?.[0] ?? next?.transitions?.[0];
  return {
    start: start ? localDateTime(dateShift(date, -1), start.time, start.dayOffset, utcOffset) : "",
    end: end ? localDateTime(end === current?.transitions?.[0] ? date : dateShift(date, 1), end.time, end.dayOffset, utcOffset) : "",
  };
}

function solarWindowPayload(window) {
  if (!window) return {};
  return { startLocal: window.startLocal ?? "", endLocal: window.endLocal ?? "", source: window.source ?? "", evidenceStatus: window.evidenceStatus ?? "" };
}

function profileWindowPayload(window, profileId) {
  if (!window || window.profileSpecific !== true || window.profileId !== profileId) return {};
  return { ...solarWindowPayload(window), profileId, profileSpecific: true, explanation: window.explanation ?? "Profile-provided window; not a universal auspiciousness claim." };
}

export function validateVakyaRows(rows) {
  const errors = [];
  const dates = [];
  const seenDates = new Set();
  if (!Array.isArray(rows)) return { valid: false, errors: ["rows must be an array"], dates };
  rows.forEach((row, index) => {
    const date = row?.GregorianDate;
    if (!row || typeof row !== "object") {
      errors.push(`row ${index}: must be an object`);
      return;
    }
    if (!row.PanchangamDateID) errors.push(`row ${index}: PanchangamDateID is required`);
    try { assertIsoDate(String(date), `row ${index} GregorianDate`); } catch (error) { errors.push(error.message); }
    if (!row.Timezone) errors.push(`row ${index}: Timezone is required`);
    if (!row.SourceLabel) errors.push(`row ${index}: SourceLabel is required`);
    if (!row.SourceVersion) errors.push(`row ${index}: SourceVersion is required`);
    if (!row.PanchangamProfileID) errors.push(`row ${index}: PanchangamProfileID is required`);
    if (!row.CalendarTradition) errors.push(`row ${index}: CalendarTradition is required`);
    if (!row.SourceRevision) errors.push(`row ${index}: SourceRevision is required`);
    if (seenDates.has(date)) errors.push(`row ${index}: duplicate GregorianDate ${date}`);
    seenDates.add(date);
    dates.push(date);
  });
  return { valid: errors.length === 0, errors, dates };
}

export function normalizeVakyaDay({ date, timezone, sourceLabel, sourceVersion, sourceRevision, locationProfileId, sourceDay, previousSourceDay, nextSourceDay, lunarMasa = "", importedAt = "", verified = false, recordState = "INCOMPLETE" }) {
  const tithi = canonicalToken(sourceDay.anga?.tithi?.atSunrise);
  const nakshatra = canonicalToken(sourceDay.anga?.nakshatra?.atSunrise);
  const utcOffset = sourceDay.location?.utcOffset ?? "+05:30";
  const tithiBoundary = boundaryFor({ date, kind: "tithi", sourceDay, previousSourceDay, nextSourceDay, utcOffset });
  const nakshatraBoundary = boundaryFor({ date, kind: "nakshatra", sourceDay, previousSourceDay, nextSourceDay, utcOffset });
  const warnings = [];
  if (!tithiBoundary.start || !tithiBoundary.end) warnings.push("TITHI_BOUNDARY_INCOMPLETE");
  if (!nakshatraBoundary.start || !nakshatraBoundary.end) warnings.push("NAKSHATRA_BOUNDARY_INCOMPLETE");
  const sourceTransition = (kind) => {
    return sourceDay.anga?.[kind]?.transitions?.[0];
  };
  const sourceTransitionLocal = (kind) => {
    const transition = sourceTransition(kind);
    return transition ? localDateTime(date, transition.time, transition.dayOffset, utcOffset) : "";
  };
  const yogaEndLocal = sourceTransitionLocal("yoga");
  const karanaEndLocal = sourceTransitionLocal("karana");
  const yogaTransition = sourceTransition("yoga");
  const karanaTransition = sourceTransition("karana");
  const boundaryAudit = { basis: "SOURCE_TRANSITIONS", engine: sourceDay.engine ?? "", previousDate: previousSourceDay?.date ?? null, nextDate: nextSourceDay?.date ?? null, ...(yogaEndLocal ? { yogaEndLocal, yogaNext: canonicalToken(yogaTransition.to) } : {}), ...(karanaEndLocal ? { karanaEndLocal, karanaNext: canonicalToken(karanaTransition.to) } : {}) };
  return {
    PanchangamDateID: `vakya-${sourceVersion}-${locationProfileId}-${date}`,
    GregorianDate: date,
    Timezone: timezone,
    PanchangamProfileID: locationProfileId,
    CalendarTradition: "VAKYA",
    Vara: WEEKDAYS[new Date(`${date}T00:00:00Z`).getUTCDay()],
    Masa: lunarMasa,
    SolarMasa: SOLAR_MASA[TAMIL_SOLAR_MASA.indexOf(sourceDay.tamilMonth)] ?? "",
    TamilMasa: sourceDay.tamilMonth ?? "",
    Paksha: pakshaFor(tithi),
    Tithi: tithi,
    Nakshatra: nakshatra,
    TithiStartLocal: tithiBoundary.start,
    TithiEndLocal: tithiBoundary.end,
    NakshatraStartLocal: nakshatraBoundary.start,
    NakshatraEndLocal: nakshatraBoundary.end,
    Yoga: canonicalToken(sourceDay.anga?.yoga?.atSunrise),
    Karana: canonicalToken(sourceDay.anga?.karana?.atSunrise),
    IsAmavasya: tithi === "AMAVASYA",
    SourceLabel: sourceLabel,
    SourceVersion: sourceVersion,
    SourceRevision: sourceRevision,
    SunriseLocal: sourceDay.sunrise ?? "",
    SunsetLocal: sourceDay.sunset ?? "",
    PanchangamDayStartLocal: localDateTime(date, sourceDay.sunrise, 0, utcOffset),
    PanchangamDayEndLocal: localDateTime(dateShift(date, 1), nextSourceDay?.sunrise ?? "", 0, utcOffset),
    SourceWarningJSON: JSON.stringify(warnings),
    BoundaryAuditJSON: JSON.stringify(boundaryAudit),
    RahuKalamJSON: JSON.stringify(solarWindowPayload(sourceDay.solarWindows?.rahuKala)),
    YamagandamJSON: JSON.stringify(solarWindowPayload(sourceDay.solarWindows?.yamagandam)),
    GulikaKalamJSON: JSON.stringify(solarWindowPayload(sourceDay.solarWindows?.gulika)),
    DurmuhurthamJSON: JSON.stringify(profileWindowPayload(sourceDay.solarWindows?.durmuhurtham, locationProfileId)),
    VarjyamJSON: JSON.stringify(profileWindowPayload(sourceDay.solarWindows?.varjyam, locationProfileId)),
    AbhijitJSON: JSON.stringify(profileWindowPayload(sourceDay.solarWindows?.abhijit, locationProfileId)),
    Verified: Boolean(verified),
    ImportedAt: importedAt,
    RecordState: recordState,
    Version: 1,
    CreatedAt: importedAt,
    CreatedBy: "vakya-adapter",
    UpdatedAt: importedAt,
    UpdatedBy: "vakya-adapter",
    DeletedAt: "",
    provenance: {
      engine: sourceDay.engine ?? "",
      engineLabel: sourceDay.engineLabel ?? "",
      sourceRevision,
      locationProfileId,
      matchingBasis: "TITHI_AND_NAKSHATRA_AT_SUNRISE",
      sunriseLocal: sourceDay.sunrise ?? "",
      sunsetLocal: sourceDay.sunset ?? "",
    },
  };
}

export function loadVakyaRuntime(sourceRoot) {
  const context = {
    console,
    Date,
    Intl,
    Math,
    JSON,
    Map,
    Set,
    Array,
    String,
    Number,
    Object,
    Boolean,
  };
  context.window = { Vakya: { Core: {}, Data: {}, Engines: {}, Observances: {} } };
  vm.createContext(context);
  for (const relativePath of MODULES) {
    const filename = path.join(sourceRoot, relativePath);
    if (!fs.existsSync(filename)) throw new Error(`VAKYA_SOURCE_MISSING: ${filename}`);
    vm.runInContext(fs.readFileSync(filename, "utf8"), context, { filename });
  }
  return context.window.Vakya;
}

export function exportVakyaDates({ sourceRoot, startDate, endDate, timezone = DEFAULT_VAKYA_PROFILE.timezone, sourceLabel = "Vakya Panchangam", sourceVersion = "unknown", sourceRevision = "unrecorded", locationProfileId = DEFAULT_VAKYA_PROFILE.id, importedAt = new Date().toISOString() }) {
  assertIsoDate(startDate, "startDate");
  assertIsoDate(endDate, "endDate");
  if (startDate > endDate) throw new Error("startDate must not be after endDate");
  const vakya = loadVakyaRuntime(sourceRoot);
  const rows = [];
  const boundarySeedDate = dateShift(startDate, -1);
  const boundarySeedSourceDay = vakya.Engines.V017.rawDay(boundarySeedDate);
  const boundarySeed = normalizeVakyaDay({
    date: boundarySeedDate,
    timezone,
    sourceLabel,
    sourceVersion,
    sourceRevision,
    locationProfileId,
    sourceDay: boundarySeedSourceDay,
    previousSourceDay: vakya.Engines.V017.rawDay(dateShift(boundarySeedDate, -1)),
    nextSourceDay: vakya.Engines.V017.rawDay(startDate),
    importedAt,
  });
  for (let date = startDate; date <= endDate; date = dateShift(date, 1)) {
    const sourceDay = vakya.Engines.V017.rawDay(date);
    const lunarMasa = vakya.Core.Intervals?.lunarMonth?.(sourceDay.sunriseMs)?.name ?? "";
    const solar = vakya.Muhurta?.SolarPeriods?.computeSolarMuhurtas({ weekday: new Date(`${date}T00:00:00Z`).getUTCDay(), sunriseMs: sourceDay.sunriseMs, sunsetMs: sourceDay.sunsetMs, nextSunriseMs: sourceDay.nextSunriseMs });
    sourceDay.solarWindows = Object.fromEntries([["rahuKala", "rahuKala"], ["yamagandam", "yamaganda"], ["gulika", "gulika"]].map(([outputKey, sourceKey]) => {
      const item = solar?.[sourceKey];
      if (!item) return [outputKey, undefined];
      const clock = (ms) => new Intl.DateTimeFormat("en-GB", { timeZone: timezone, hour: "2-digit", minute: "2-digit", hour12: false }).format(new Date(ms));
      return [outputKey, { startLocal: clock(item.startMs), endLocal: clock(item.endMs), source: item.source, evidenceStatus: item.evidenceStatus }];
    }));
    const previousSourceDay = vakya.Engines.V017.rawDay(dateShift(date, -1));
    const nextSourceDay = vakya.Engines.V017.rawDay(dateShift(date, 1));
    rows.push(normalizeVakyaDay({ date, timezone, sourceLabel, sourceVersion, sourceRevision, locationProfileId, sourceDay, previousSourceDay, nextSourceDay, lunarMasa, importedAt }));
  }
  // A source day can carry the same anga across a civil-date boundary while
  // exposing the transition only on the first day of that interval. Carry the
  // audited interval start forward when the adjacent source row confirms the
  // same tithi/nakshatra; never invent a timestamp for a changed anga.
  for (let index = 0; index < rows.length; index += 1) {
    const previous = rows[index - 1] ?? boundarySeed;
    const current = rows[index];
    if (current.Tithi === previous.Tithi && !current.TithiStartLocal && previous.TithiStartLocal) current.TithiStartLocal = previous.TithiStartLocal;
    if (current.Nakshatra === previous.Nakshatra && !current.NakshatraStartLocal && previous.NakshatraStartLocal) current.NakshatraStartLocal = previous.NakshatraStartLocal;
  }
  const validation = validateVakyaRows(rows);
  if (!validation.valid) throw new Error(`VAKYA_EXPORT_INVALID: ${validation.errors.join("; ")}`);
  return rows;
}

function parseArgs(argv) {
  const args = {};
  for (let index = 0; index < argv.length; index += 1) {
    if (!argv[index].startsWith("--")) throw new Error(`Unknown argument: ${argv[index]}`);
    const key = argv[index].slice(2).replace(/-([a-z])/g, (_, letter) => letter.toUpperCase());
    args[key] = argv[index + 1] ?? "";
    index += 1;
  }
  return args;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  try {
    const args = parseArgs(process.argv.slice(2));
    const root = args.root || process.env.VAKYA_PANCHANGAM_ROOT;
    if (!root || !args.start || !args.end) throw new Error("Usage: node scripts/panchangam/vakya_adapter.mjs --root PATH --start YYYY-MM-DD --end YYYY-MM-DD [--output FILE]");
    const rows = exportVakyaDates({ sourceRoot: root, startDate: args.start, endDate: args.end, timezone: args.timezone || DEFAULT_VAKYA_PROFILE.timezone, sourceLabel: args.sourceLabel || "Vakya Panchangam", sourceVersion: args.sourceVersion || "unknown", sourceRevision: args.sourceRevision || "unrecorded", locationProfileId: args.locationProfileId || DEFAULT_VAKYA_PROFILE.id });
    const output = JSON.stringify(rows, null, 2);
    if (args.output) fs.writeFileSync(args.output, `${output}\n`);
    else process.stdout.write(`${output}\n`);
  } catch (error) {
    console.error(error instanceof Error ? error.message : error);
    process.exitCode = 1;
  }
}
