import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";

const MODULES = [
  "src/core/dates.js",
  "src/data/ravi.js",
  "src/engine/vakya-v017.js",
  "src/calendar/panchanga-intervals.js",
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

export function normalizeVakyaDay({ date, timezone, sourceLabel, sourceVersion, sourceRevision, locationProfileId, sourceDay, importedAt = "", verified = false, recordState = "INCOMPLETE" }) {
  const tithi = canonicalToken(sourceDay.anga?.tithi?.atSunrise);
  const nakshatra = canonicalToken(sourceDay.anga?.nakshatra?.atSunrise);
  return {
    PanchangamDateID: `vakya-${sourceVersion}-${locationProfileId}-${date}`,
    GregorianDate: date,
    Timezone: timezone,
    PanchangamProfileID: locationProfileId,
    CalendarTradition: "VAKYA",
    Masa: "",
    Paksha: pakshaFor(tithi),
    Tithi: tithi,
    Nakshatra: nakshatra,
    IsAmavasya: tithi === "AMAVASYA",
    SourceLabel: sourceLabel,
    SourceVersion: sourceVersion,
    SourceRevision: sourceRevision,
    SunriseLocal: sourceDay.sunrise ?? "",
    SunsetLocal: sourceDay.sunset ?? "",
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
  for (let date = startDate; date <= endDate; date = dateShift(date, 1)) {
    const sourceDay = vakya.Engines.V017.rawDay(date);
    rows.push(normalizeVakyaDay({ date, timezone, sourceLabel, sourceVersion, sourceRevision, locationProfileId, sourceDay, importedAt }));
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
