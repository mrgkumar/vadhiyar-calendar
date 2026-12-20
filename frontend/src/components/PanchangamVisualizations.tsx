import { useState } from "react";
import type { PanchangamDateRecord } from "../db/database";
import { parseBoundaryAudit, rituIndexFromLabel, sectorPath, solarMonthIndex, wheelPoint } from "../domain/panchangamVisualization";

export type PanchangamViewMode = "mechanical" | "cakra" | "read";
type FormatToken = (value?: string) => string;

const TITHI_ORDER = ["SHUKLA_PRATHAMA", "SHUKLA_DVITIYA", "SHUKLA_TRITIYA", "SHUKLA_CHATURTHI", "SHUKLA_PANCHAMI", "SHUKLA_SHASHTHI", "SHUKLA_SAPTAMI", "SHUKLA_ASHTAMI", "SHUKLA_NAVAMI", "SHUKLA_DASAMI", "SHUKLA_EKADASHI", "SHUKLA_DVADASHI", "SHUKLA_TRAYODASHI", "SHUKLA_CHATURDASHI", "PAURNAMI", "KRISHNA_PRATHAMA", "KRISHNA_DVITIYA", "KRISHNA_TRITIYA", "KRISHNA_CHATURTHI", "KRISHNA_PANCHAMI", "KRISHNA_SHASHTHI", "KRISHNA_SAPTAMI", "KRISHNA_ASHTAMI", "KRISHNA_NAVAMI", "KRISHNA_DASAMI", "KRISHNA_EKADASHI", "KRISHNA_DVADASHI", "KRISHNA_TRAYODASHI", "KRISHNA_CHATURDASHI", "AMAVASYA"];
const SOLAR_MONTHS = [
  { tamil: "சித்திரை", english: "Meṣa" }, { tamil: "வைகாசி", english: "Vṛṣabha" }, { tamil: "ஆனி", english: "Mithuna" },
  { tamil: "ஆடி", english: "Karkaṭaka" }, { tamil: "ஆவணி", english: "Siṃha" }, { tamil: "புரட்டாசி", english: "Kanyā" },
  { tamil: "ஐப்பசி", english: "Tulā" }, { tamil: "கார்த்திகை", english: "Vṛścika" }, { tamil: "மார்கழி", english: "Dhanus" },
  { tamil: "தை", english: "Makara" }, { tamil: "மாசி", english: "Kumbha" }, { tamil: "பங்குனி", english: "Mīna" },
];
const RITUS = [
  { tamil: "வசந்தம்", english: "Vasanta" }, { tamil: "க்ரீஷ்மம்", english: "Grīṣma" }, { tamil: "வர்ஷா", english: "Varṣā" },
  { tamil: "ஶரத்", english: "Śarad" }, { tamil: "ஹேமந்தம்", english: "Hemanta" }, { tamil: "ஶிஶிரம்", english: "Śiśira" },
];
function timePart(value?: string): string | undefined {
  return value?.match(/T(\d{2}:\d{2})/)?.[1] ?? (value?.match(/^(\d{2}:\d{2})$/)?.[1]);
}

function activeSolarMonth(row: PanchangamDateRecord): number {
  return solarMonthIndex(row.tamilMasa) ?? solarMonthIndex(row.solarMasa) ?? 0;
}

function activeRitu(monthIndex: number): number {
  return Math.floor(monthIndex / 2);
}

function activeRituForName(name: string, fallback: number): number {
  return rituIndexFromLabel(name) ?? fallback;
}

function transitionLabel(value: string | undefined, selectedDate: string): string {
  const match = value?.match(/^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2})/);
  if (!match) return value ?? "—";
  if (match[1] === selectedDate) return `Today · ${match[2]}`;
  return `${match[1].slice(8, 10)}-${match[1].slice(5, 7)} · ${match[2]}`;
}

function nextName(value?: string, formatToken?: FormatToken): string {
  return value && formatToken ? formatToken(value) : "—";
}

export function MechanicalPanchangam({ row, nextTithi, nextNakshatra, formatToken, tamil, yearName, ayana, rituName, onRead }: { row: PanchangamDateRecord; nextTithi?: string; nextNakshatra?: string; formatToken: FormatToken; tamil: boolean; yearName: string; ayana: string; rituName: string; onRead: () => void }) {
  const boundaries = parseBoundaryAudit(row.boundaryAuditJSON);
  const fields = [
    { id: "nakshatra", label: tamil ? "நட்சத்திரம் / Nakṣatra" : "Nakṣatra", value: formatToken(row.nakshatra), detail: row.nakshatraEndLocal ? `Until ${timePart(row.nakshatraEndLocal)}` : "Time unavailable", next: nextName(nextNakshatra, formatToken), tone: "blue" },
    { id: "yoga", label: tamil ? "யோகம்" : "Yoga", value: formatToken(row.yoga), detail: transitionLabel(boundaries.yogaEndLocal, row.gregorianDate), next: nextName(boundaries.yogaNext, formatToken), tone: "green" },
    { id: "karana", label: tamil ? "கரணம்" : "Karaṇa", value: formatToken(row.karana), detail: transitionLabel(boundaries.karanaEndLocal, row.gregorianDate), next: nextName(boundaries.karanaNext, formatToken), tone: "amber" },
  ];
  return <section className="panchangam-mechanical" aria-label={tamil ? "இயந்திர பஞ்சாங்கம்" : "Mechanical Pañcāṅgam"}>
    <div className="mechanical-context"><span>{tamil ? "வருடம்" : "Year"}<strong>{yearName}</strong></span><span>{tamil ? "பக்ஷம்" : "Pakṣa"}<strong>{row.paksha ?? "—"}</strong></span><span>{tamil ? "அயனம்" : "Ayana"}<strong>{ayana}</strong></span><span>{tamil ? "ருது" : "Ṛtu"}<strong>{rituName}</strong></span></div>
    <div className="mechanical-focus"><div className="mechanical-focus-copy"><small>{tamil ? "முக்கிய திதி" : "Current Tithi"}</small><strong>{formatToken(row.tithi)}</strong><span>{row.tithiEndLocal ? `${tamil ? "முடிவு" : "Until"} · ${timePart(row.tithiEndLocal)}` : "—"}</span><em>{tamil ? "அடுத்தது" : "Next"} · {nextName(nextTithi, formatToken)}</em></div><div className="tithi-position" aria-label={`${formatToken(row.tithi)} position`}><span>{Math.max(1, TITHI_ORDER.indexOf(row.tithi ?? "") + 1)}</span><small>/ 30</small></div></div>
    <div className="mechanical-rows">{fields.map((field) => <article className={`mechanical-row ${field.tone}`} key={field.id}><div><small>{field.label}</small><strong>{field.value}</strong></div><div><span>{field.detail}</span><em>{tamil ? "அடுத்தது" : "Next"} · {field.next}</em></div></article>)}</div>
    <div className="mechanical-actions"><button type="button" onClick={onRead}>{tamil ? "ஸங்கல்பம் வாசிக்க" : "Read Saṅkalpam"}</button><span>{tamil ? "மாற்ற நேரங்கள் மூலத் தரவிலிருந்து" : "Transition times are source-backed"}</span></div>
  </section>;
}

function SolarWheel({ row, tamil, yearName, ayana, rituName }: { row: PanchangamDateRecord; tamil: boolean; yearName: string; ayana: string; rituName: string }) {
  const monthIndex = activeSolarMonth(row);
  const rituIndex = activeRituForName(rituName, activeRitu(monthIndex));
  return <div className="cycle-wheel-card"><div className="cycle-wheel-heading"><h3>{tamil ? "சூரிய கால சக்கரம்" : "Solar Kāla Cakra"}</h3><span>{tamil ? "12 மாதங்கள் · 6 ருதுக்கள்" : "12 Māsa · 6 Ṛtu"}</span></div><svg className="cycle-wheel" viewBox="0 0 360 360" role="img" aria-label={`${SOLAR_MONTHS[monthIndex][tamil ? "tamil" : "english"]} · ${RITUS[rituIndex][tamil ? "tamil" : "english"]}`}><title>{SOLAR_MONTHS[monthIndex][tamil ? "tamil" : "english"]} · {RITUS[rituIndex][tamil ? "tamil" : "english"]}</title>{SOLAR_MONTHS.map((month, index) => { const active = index === monthIndex; const [x, y] = wheelPoint(147, index * 30 + 15); return <g key={month.english}><path className={`cycle-sector month-sector${active ? " active" : ""}`} d={sectorPath(173, 121, index * 30, (index + 1) * 30)} /><text className={`cycle-label${active ? " active" : ""}`} x={x} y={y} textAnchor="middle" dominantBaseline="central">{month[tamil ? "tamil" : "english"]}</text></g>; })}{RITUS.map((ritu, index) => { const active = index === rituIndex; const [x, y] = wheelPoint(99, index * 60 + 30); return <g key={ritu.english}><path className={`cycle-sector ritu-sector${active ? " active" : ""}`} d={sectorPath(118, 79, index * 60, (index + 1) * 60)} /><text className={`cycle-label ritu-label${active ? " active" : ""}`} x={x} y={y} textAnchor="middle" dominantBaseline="central">{ritu[tamil ? "tamil" : "english"]}</text></g>; })}<circle className="cycle-core" cx="180" cy="180" r="76" /><text className="cycle-center-small" x="180" y="145" textAnchor="middle">{yearName}</text><text className="cycle-center-main" x="180" y="178" textAnchor="middle">{SOLAR_MONTHS[monthIndex][tamil ? "tamil" : "english"]}</text><text className="cycle-center-small" x="180" y="208" textAnchor="middle">{ayana}</text></svg><p className="cycle-summary"><strong>{SOLAR_MONTHS[monthIndex][tamil ? "tamil" : "english"]}</strong> · {RITUS[rituIndex][tamil ? "tamil" : "english"]} · {yearName} · {ayana}</p></div>;
}

function LunarWheel({ row, nextTithi, formatToken, tamil }: { row: PanchangamDateRecord; nextTithi?: string; formatToken: FormatToken; tamil: boolean }) {
  const index = Math.max(0, TITHI_ORDER.indexOf(row.tithi ?? ""));
  const tithi = formatToken(row.tithi);
  const paksha = row.paksha === "KRISHNA" ? (tamil ? "க்ருஷ்ண பக்ஷம்" : "Kṛṣṇa Pakṣa") : (tamil ? "ஶுக்ல பக்ஷம்" : "Śukla Pakṣa");
  const end = timePart(row.tithiEndLocal);
  return <div className="cycle-wheel-card"><div className="cycle-wheel-heading"><h3>{tamil ? "சந்திர கால சக்கரம்" : "Lunar Kāla Cakra"}</h3><span>{tamil ? "30 திதிகள் · 2 பக்ஷங்கள்" : "30 Tithi · 2 Pakṣa"}</span></div><svg className="cycle-wheel" viewBox="0 0 360 360" role="img" aria-label={`${paksha} · ${tithi}`}><title>{paksha} · {tithi}</title>{TITHI_ORDER.map((name, sectorIndex) => { const active = sectorIndex === index; const [x, y] = wheelPoint(148, sectorIndex * 12 + 6); return <g key={name}><path className={`cycle-sector ${sectorIndex < 15 ? "waxing-sector" : "waning-sector"}${active ? " active" : ""}`} d={sectorPath(172, 121, sectorIndex * 12, (sectorIndex + 1) * 12)} /><text className={`tithi-number${active ? " active" : ""}`} x={x} y={y} textAnchor="middle" dominantBaseline="central">{sectorIndex % 15 + 1}</text></g>; })}<circle className="cycle-core" cx="180" cy="180" r="116" /><text className="cycle-center-small" x="180" y="135" textAnchor="middle">{paksha}</text><text className="cycle-center-main" x="180" y="178" textAnchor="middle">{tithi}</text><text className="cycle-center-time" x="180" y="212" textAnchor="middle">{end ? `Until ${end}` : "Time unavailable"}</text><text className="cycle-center-small" x="180" y="242" textAnchor="middle">{nextTithi ? `Next · ${formatToken(nextTithi)}` : ""}</text></svg><p className="cycle-summary"><strong>{tithi}</strong> · {paksha} · {end ? `${tamil ? "முடிவு" : "Until"} ${end}` : "—"} · {tamil ? "அடுத்தது" : "Next"} {formatToken(nextTithi)}</p></div>;
}

export function KalaCakra({ row, nextTithi, formatToken, tamil, yearName, ayana, rituName }: { row: PanchangamDateRecord; nextTithi?: string; formatToken: FormatToken; tamil: boolean; yearName: string; ayana: string; rituName: string }) {
  return <section className="panchangam-cakra" aria-label={tamil ? "கால சக்கரங்கள்" : "Kāla Cakra wheels"}><div className="cycle-wheel-grid"><SolarWheel row={row} tamil={tamil} yearName={yearName} ayana={ayana} rituName={rituName} /><LunarWheel row={row} nextTithi={nextTithi} formatToken={formatToken} tamil={tamil} /></div><p className="cycle-note">{tamil ? "சக்கரங்கள் நிலையான வரிசையில் காட்டப்படுகின்றன; செயலில் உள்ள பகுதி மட்டுமே முன்னிலைப்படுத்தப்படுகிறது." : "The cycles keep a fixed order; only the authoritative active positions are highlighted."}</p></section>;
}

export function RecitationMode({ parts, tamil, onBack }: { parts: Array<{ text: string }>; tamil: boolean; onBack: () => void }) {
  const [frozen, setFrozen] = useState<Array<{ text: string }> | undefined>();
  const [fontSize, setFontSize] = useState(1.12);
  const activeParts = frozen ?? parts;
  const plainText = activeParts.map((part) => part.text).join("");
  const copy = () => { const clipboard = globalThis.navigator?.clipboard; if (clipboard) void clipboard.writeText(plainText); };
  return <section className="recitation-focus" aria-label={tamil ? "ஸங்கல்பம் வாசிப்பு" : "Saṅkalpam recitation"}><div className="recitation-focus-actions"><button type="button" className="secondary" onClick={onBack}>← {tamil ? "பஞ்சாங்கம்" : "Pañcāṅgam"}</button><div><button type="button" className="secondary" onClick={() => setFontSize((value) => Math.max(.9, value - .08))}>A−</button><button type="button" className="secondary" onClick={() => setFontSize((value) => Math.min(1.7, value + .08))}>A+</button><button type="button" onClick={copy}>{tamil ? "நகலெடு" : "Copy"}</button></div></div><p className="recitation-freeze"><button type="button" className="secondary" onClick={() => setFrozen(frozen ? undefined : parts)}>{frozen ? (tamil ? "நிலையை விடுவி" : "Unfreeze") : (tamil ? "நிலைப்படுத்து" : "Freeze")}</button>{frozen && <span>{tamil ? "தேர்ந்தெடுத்த உரை நிலைப்படுத்தப்பட்டது" : "Snapshot frozen"}</span>}</p><p className="recitation-text" style={{ fontSize: `${fontSize}rem` }}>{activeParts.map((part, index) => <span key={`${part.text}-${index}`}>{part.text}</span>)}</p></section>;
}
