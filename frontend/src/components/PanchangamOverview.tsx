import { useMemo, useState } from "react";
import type { PanchangamDateRecord } from "../db/database";

type PanchangamLanguage = "ta" | "en";

const TITHI_SEQUENCE = ["SHUKLA_PRATHAMA", "SHUKLA_DVITIYA", "SHUKLA_TRITIYA", "SHUKLA_CHATURTHI", "SHUKLA_PANCHAMI", "SHUKLA_SHASHTHI", "SHUKLA_SAPTAMI", "SHUKLA_ASHTAMI", "SHUKLA_NAVAMI", "SHUKLA_DASAMI", "SHUKLA_EKADASHI", "SHUKLA_DVADASHI", "SHUKLA_TRAYODASHI", "SHUKLA_CHATURDASHI", "PAURNAMI", "KRISHNA_PRATHAMA", "KRISHNA_DVITIYA", "KRISHNA_TRITIYA", "KRISHNA_CHATURTHI", "KRISHNA_PANCHAMI", "KRISHNA_SHASHTHI", "KRISHNA_SAPTAMI", "KRISHNA_ASHTAMI", "KRISHNA_NAVAMI", "KRISHNA_DASAMI", "KRISHNA_EKADASHI", "KRISHNA_DVADASHI", "KRISHNA_TRAYODASHI", "KRISHNA_CHATURDASHI", "AMAVASYA"];
const NAKSHATRA_SEQUENCE = ["ASHWINI", "BHARANI", "KRITTIKA", "ROHINI", "MRIGASHIRA", "ARDRA", "PUNARVASU", "PUSHYA", "ASHLESHA", "MAGHA", "PURVA_PHALGUNI", "UTTARA_PHALGUNI", "HASTA", "CHITRA", "SWATI", "VISHAKHA", "ANURADHA", "JYESHTHA", "MOOLA", "PURVA_ASHADHA", "UTTARA_ASHADHA", "SRAVANA", "DHANISHTHA", "SHATABHISHA", "PURVA_BHADRAPADA", "UTTARA_BHADRAPADA", "REVATI"];

function decodeWindow(value?: string): { startLocal?: string; endLocal?: string } | undefined {
  if (!value) return undefined;
  try {
    const parsed = JSON.parse(value) as unknown;
    if (!parsed || typeof parsed !== "object") return undefined;
    const record = parsed as Record<string, unknown>;
    return {
      ...(typeof record.startLocal === "string" ? { startLocal: record.startLocal } : {}),
      ...(typeof record.endLocal === "string" ? { endLocal: record.endLocal } : {}),
    };
  } catch {
    return undefined;
  }
}

function WindowLine({ label, value }: { label: string; value?: string }) {
  const window = decodeWindow(value);
  if (!window?.startLocal && !window?.endLocal) return null;
  return <span>{label}: {window.startLocal ?? "?"}–{window.endLocal ?? "?"}</span>;
}

function formatToken(value?: string): string {
  if (!value) return "—";
  return value.toLocaleLowerCase("en-IN").split("_").map((part) => part ? `${part[0].toLocaleUpperCase("en-IN")}${part.slice(1)}` : part).join(" ");
}

function formatDate(value: string): string {
  const match = value.match(/^(\d{4})-(\d{2})-(\d{2})$/);
  return match ? `${match[3]}-${match[2]}-${match[1]}` : value;
}

function adjacentValue(value: string | undefined, sequence: string[], offset: number): string | undefined {
  if (!value) return undefined;
  const index = sequence.indexOf(value);
  return index < 0 ? undefined : sequence[(index + offset + sequence.length) % sequence.length];
}

function formatTransition(value: string | undefined, selectedDate: string): string {
  if (!value) return "Not supplied by source";
  const match = value.match(/^(\d{4})-(\d{2})-(\d{2})T(\d{2}:\d{2})/);
  if (!match) return value;
  const date = `${match[1]}-${match[2]}-${match[3]}`;
  const offset = new Date(`${selectedDate}T00:00:00Z`).getTime() - new Date(`${date}T00:00:00Z`).getTime();
  const relative = offset === 86_400_000 ? "Yesterday" : offset === 0 ? "Today" : offset === -86_400_000 ? "Tomorrow" : `${match[3]}-${match[2]}-${match[1]}`;
  return `${relative} · ${match[4]}`;
}

function transitionTone(value: string | undefined, selectedDate: string): "past" | "current" | "future" | "neutral" {
  if (!value) return "neutral";
  const match = value.match(/^(\d{4})-(\d{2})-(\d{2})T/);
  if (!match) return "neutral";
  const offset = new Date(`${selectedDate}T00:00:00Z`).getTime() - new Date(`${match[1]}-${match[2]}-${match[3]}T00:00:00Z`).getTime();
  return offset > 0 ? "past" : offset === 0 ? "current" : "future";
}

function TransitionLine({ label, start, end, previous, next, selectedDate }: { label: string; start?: string; end?: string; previous?: string; next?: string; selectedDate: string }) {
  return <div className="transition-line"><div className="transition-sequence"><span>Previous: {formatToken(previous)}</span><strong>Current: {label}</strong><span>Next: {formatToken(next)}</span></div><span className="transition-window" title={`${start ?? "Not supplied"} → ${end ?? "Not supplied"}`}><span className={`transition-time ${transitionTone(start, selectedDate)}`}>{formatTransition(start, selectedDate)}</span><span className="transition-arrow" aria-hidden="true"> → </span><span className={`transition-time ${transitionTone(end, selectedDate)}`}>{formatTransition(end, selectedDate)}</span></span></div>;
}

export function PanchangamOverview({ dates }: { dates: PanchangamDateRecord[] }) {
  const ordered = useMemo(() => [...dates].sort((left, right) => left.gregorianDate.localeCompare(right.gregorianDate)), [dates]);
  const [selectedDate, setSelectedDate] = useState(ordered[0]?.gregorianDate ?? "");
  const activeDate = ordered.some((date) => date.gregorianDate === selectedDate) ? selectedDate : ordered[0]?.gregorianDate ?? "";
  const selectedIndex = Math.max(0, ordered.findIndex((date) => date.gregorianDate === activeDate));
  const row = ordered[selectedIndex];
  const [language, setLanguage] = useState<PanchangamLanguage>("ta");
  const tamil = language === "ta";
  const previousTithi = adjacentValue(row?.tithi, TITHI_SEQUENCE, -1);
  const nextTithi = adjacentValue(row?.tithi, TITHI_SEQUENCE, 1);
  const previousNakshatra = adjacentValue(row?.nakshatra, NAKSHATRA_SEQUENCE, -1);
  const nextNakshatra = adjacentValue(row?.nakshatra, NAKSHATRA_SEQUENCE, 1);
  const timeline = ordered.slice(Math.max(0, selectedIndex - 2), Math.min(ordered.length, selectedIndex + 3));
  const moveDate = (offset: number) => {
    const next = Math.min(Math.max(selectedIndex + offset, 0), ordered.length - 1);
    if (ordered[next]) setSelectedDate(ordered[next].gregorianDate);
  };
  return <section className="panel" data-testid="panchangam-overview">
    <div className="section-heading"><div><p className="eyebrow">{tamil ? "வாக்கிய மூலம் · தினசரி குறிப்பு" : "Vakya source · curated daily reference"}</p><h2>Panchangam</h2></div><div className="panchangam-heading-actions"><label className="language-picker">மொழி / Language<select aria-label="Panchangam language" value={language} onChange={(event) => setLanguage(event.target.value as PanchangamLanguage)}><option value="ta">தமிழ்</option><option value="en">English</option></select></label><span className="status-badge">VAKYA · Thanjavur</span></div></div>
    <p className="muted">{tamil ? "தஞ்சாவூர், தமிழ்நாடு · Asia/Kolkata. தேதிகளும் மாற்ற நேரங்களும் இறக்குமதி செய்யப்பட்ட வாக்கிய மூலத்திலிருந்து பெறப்படுகின்றன." : "Vakya Panchangam for Thanjavur, Tamil Nadu · Asia/Kolkata. Dates and transitions come from the imported source."}</p>
    {!row ? <p className="muted">No Vakya Panchangam rows are available in the authorized cache yet.</p> : <>
      <div className="panchangam-controls"><label>{tamil ? "தேதி" : "View date"}<input aria-label="Panchangam date" type="date" min={ordered[0].gregorianDate} max={ordered.at(-1)?.gregorianDate} value={row.gregorianDate} onChange={(event) => setSelectedDate(event.target.value)} /></label><div className="row-actions"><button type="button" className="secondary" onClick={() => moveDate(-1)} disabled={selectedIndex === 0}>{tamil ? "முந்தைய நாள்" : "Previous day"}</button><button type="button" className="secondary" onClick={() => moveDate(1)} disabled={selectedIndex === ordered.length - 1}>{tamil ? "அடுத்த நாள்" : "Next day"}</button></div></div>
      <div className="panchangam-grid">
        <div><small>{tamil ? "கிரிகோரியன் தேதி" : "Gregorian date"}</small><strong>{formatDate(row.gregorianDate)}</strong></div>
        <div><small>{tamil ? "வாரம்" : "Vara"}</small><strong>{row.vara ?? "—"}</strong></div>
        <div><small>திதி / Tithi</small><strong>{formatToken(row.tithi)}</strong></div>
        <div><small>நட்சத்திரம் / Nakshatra</small><strong>{formatToken(row.nakshatra)}</strong></div>
        <div><small>சூரிய உதயம் / Sunrise</small><strong>{row.sunriseLocal ?? "—"}</strong></div>
        <div><small>சூரிய அஸ்தமனம் / Sunset</small><strong>{row.sunsetLocal ?? "—"}</strong></div>
      </div>
      <div className="panchangam-detail-grid">
        <div className="panchangam-detail-block"><h3>{tamil ? "திதி மாற்றம் / Tithi transition" : "Tithi transition"}</h3><TransitionLine label={formatToken(row.tithi)} previous={previousTithi} next={nextTithi} start={row.tithiStartLocal} end={row.tithiEndLocal} selectedDate={row.gregorianDate} /></div>
        <div className="panchangam-detail-block"><h3>{tamil ? "நட்சத்திர மாற்றம் / Nakshatra transition" : "Nakshatra transition"}</h3><TransitionLine label={formatToken(row.nakshatra)} previous={previousNakshatra} next={nextNakshatra} start={row.nakshatraStartLocal} end={row.nakshatraEndLocal} selectedDate={row.gregorianDate} /></div>
      </div>
      <div className="panchangam-detail-block sankalpam-block"><div className="section-heading"><h3>Sankalpam context</h3><span className="status-badge">SOURCE CONTEXT</span></div><p className="muted">{tamil ? "சங்கல்பம் தயாரிக்க இந்த பஞ்சாங்கச் சூழலைப் பயன்படுத்தவும். முழு சடங்கு உரை நோக்கம் / பிரயோகத்தைப் பொறுத்தது." : "Use this Panchanga context when preparing a ceremony-specific Sankalpam. Exact ritual wording remains purpose/prayoga-specific."}</p><div className="sankalpam-fields"><span><small>Lunar Māsa</small><strong>{row.masa || "Not supplied by source"}</strong></span><span><small>Solar Māsa</small><strong>{row.solarMasa || "—"}</strong></span><span><small>Tamil Māsa</small><strong>{row.tamilMasa || "—"}</strong></span><span><small>Paksha</small><strong>{row.paksha || "—"}</strong></span><span><small>Vara</small><strong>{row.vara || "—"}</strong></span><span><small>Tithi</small><strong>{row.tithi || "—"}</strong></span><span><small>Nakshatra</small><strong>{row.nakshatra || "—"}</strong></span><span><small>Yoga</small><strong>{row.yoga || "—"}</strong></span><span><small>Karaṇa</small><strong>{row.karana || "—"}</strong></span><span><small>Place / timezone</small><strong>Thanjavur · {row.timezone}</strong></span></div></div>
      <div className="panchangam-windows"><WindowLine label="Rahu Kalam" value={row.rahuKalamJSON} /><WindowLine label="Yamagandam" value={row.yamagandamJSON} /><WindowLine label="Gulika Kalam" value={row.gulikaKalamJSON} /></div>
      <p className="muted">Source: {row.sourceLabel ?? "Vakya Panchangam"} · {row.sourceVersion}{row.sourceRevision ? ` · revision ${row.sourceRevision}` : ""}{row.verified ? " · verified" : " · awaiting review"}</p>
      <div className="panchangam-timeline" aria-label="Panchangam timeline"><div className="timeline-heading"><small>Nearby dates</small><span>{selectedIndex + 1} of {ordered.length}</span></div>{timeline.map((date) => <button type="button" key={date.id} className={date.gregorianDate === row.gregorianDate ? "timeline-day active" : "timeline-day"} onClick={() => setSelectedDate(date.gregorianDate)}><strong>{formatDate(date.gregorianDate)}</strong><span>{formatToken(date.tithi) || "Tithi pending"}</span><span>{formatToken(date.nakshatra) || "Nakshatra pending"}</span></button>)}</div>
    </>}
  </section>;
}
