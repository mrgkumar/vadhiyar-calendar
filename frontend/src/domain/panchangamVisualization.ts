/** Presentation-only helpers for the Pañcāṅgam visualizations.
 *
 * These helpers consume already-resolved Vākya values. They do not calculate
 * astronomy or infer missing transition dates.
 */

export const KARANA_SEQUENCE = [
  "KIMSTUGHNA",
  "BAVA", "BALAVA", "KAULAVA", "TAITILA", "GARA", "VANIJA", "VISTI",
  "BAVA", "BALAVA", "KAULAVA", "TAITILA", "GARA", "VANIJA", "VISTI",
  "BAVA", "BALAVA", "KAULAVA", "TAITILA", "GARA", "VANIJA", "VISTI",
  "BAVA", "BALAVA", "KAULAVA", "TAITILA", "GARA", "VANIJA", "VISTI",
  "BAVA", "BALAVA", "KAULAVA", "TAITILA", "GARA", "VANIJA", "VISTI",
  "BAVA", "BALAVA", "KAULAVA", "TAITILA", "GARA", "VANIJA", "VISTI",
  "BAVA", "BALAVA", "KAULAVA", "TAITILA", "GARA", "VANIJA", "VISTI",
  "BAVA", "BALAVA", "KAULAVA", "TAITILA", "GARA", "VANIJA", "VISTI",
  "SAKUNI", "CATUSPADA", "NAGA",
];

const SOLAR_MONTH_ALIASES: Record<string, number> = {
  "சித்திரை": 0, Cittirai: 0, Chittirai: 0,
  "வைகாசி": 1, Vaikāsi: 1, Vaikasi: 1,
  "ஆனி": 2, Āni: 2, Ani: 2,
  "ஆடி": 3, Ādi: 3, Aadi: 3,
  "ஆவணி": 4, Āvaṇi: 4, Avani: 4,
  "புரட்டாசி": 5, Purattāsi: 5, Purattasi: 5,
  "ஐப்பசி": 6, Aippasi: 6,
  "கார்த்திகை": 7, Kārttikai: 7, Karthikai: 7,
  "மார்கழி": 8, Mārgaḻi: 8, Margazhi: 8, Margali: 8,
  "தை": 9, Tai: 9,
  "மாசி": 10, Māsi: 10, Masi: 10,
  "பங்குனி": 11, Paṅguni: 11, Panguni: 11,
};

const RITU_ALIASES: Array<string[]> = [
  ["வசந்த", "Vasanta"],
  ["க்ரீஷ்ம", "Grīṣma", "Grishma"],
  ["வர்ஷா", "Varṣā", "Varsha"],
  ["ஶரத்", "Sharad", "Śarad"],
  ["ஹேமந்த", "Hemanta"],
  ["ஶிஶிர", "Shishira", "Śiśira"],
];

export function solarMonthIndex(value?: string): number | undefined {
  if (!value) return undefined;
  return SOLAR_MONTH_ALIASES[value];
}

export function rituIndexFromLabel(value?: string): number | undefined {
  if (!value) return undefined;
  const index = RITU_ALIASES.findIndex((aliases) => aliases.some((alias) => value.includes(alias)));
  return index >= 0 ? index : undefined;
}

export function wheelPoint(radius: number, degrees: number): [number, number] {
  const radians = degrees * Math.PI / 180;
  return [180 + radius * Math.sin(radians), 180 - radius * Math.cos(radians)];
}

export function sectorPath(outer: number, inner: number, start: number, end: number): string {
  const [aX, aY] = wheelPoint(outer, start);
  const [bX, bY] = wheelPoint(outer, end);
  const [cX, cY] = wheelPoint(inner, end);
  const [dX, dY] = wheelPoint(inner, start);
  const largeArc = end - start > 180 ? 1 : 0;
  return `M${aX} ${aY} A${outer} ${outer} 0 ${largeArc} 1 ${bX} ${bY} L${cX} ${cY} A${inner} ${inner} 0 ${largeArc} 0 ${dX} ${dY} Z`;
}

export function karanaPosition(tithiOrdinal: number, half: 1 | 2): number {
  if (!Number.isInteger(tithiOrdinal) || tithiOrdinal < 1 || tithiOrdinal > 30) {
    throw new RangeError("Tithi ordinal must be between 1 and 30");
  }
  return 2 * (tithiOrdinal - 1) + (half - 1);
}

export function parseBoundaryAudit(value?: string): Record<string, string> {
  if (!value) return {};
  try {
    const parsed: unknown = JSON.parse(value);
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) return {};
    return Object.fromEntries(Object.entries(parsed).filter(([, item]) => typeof item === "string")) as Record<string, string>;
  } catch {
    return {};
  }
}

export type TimelineInterval = { start: number; end: number; index: number };

export type TimelineTrack = {
  initialIndex: number;
  events: Array<{ at: number; index: number }>;
};

export function timelineIntervals(windowStart: number, windowEnd: number, track: TimelineTrack): TimelineInterval[] {
  if (!(windowEnd > windowStart)) throw new RangeError("Timeline end must be after start");
  const result: TimelineInterval[] = [];
  let start = windowStart;
  let index = track.initialIndex;
  for (const event of track.events) {
    if (!(event.at > start && event.at < windowEnd)) throw new RangeError("Timeline events must be strictly inside the window");
    result.push({ start, end: event.at, index });
    start = event.at;
    index = event.index;
  }
  result.push({ start, end: windowEnd, index });
  return result;
}

export function selectedIndexAt(windowStart: number, windowEnd: number, track: TimelineTrack, instant: number): number {
  if (instant < windowStart || instant >= windowEnd) throw new RangeError("Instant outside half-open timeline window");
  let index = track.initialIndex;
  for (const event of track.events) {
    if (event.at > instant) break;
    index = event.index;
  }
  return index;
}
