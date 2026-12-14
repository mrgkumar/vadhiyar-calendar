import { useMemo, useState, type CSSProperties } from "react";
import type { PanchangamDateRecord } from "../db/database";

type PanchangamLanguage = "ta" | "en";

const TITHI_SEQUENCE = ["SHUKLA_PRATHAMA", "SHUKLA_DVITIYA", "SHUKLA_TRITIYA", "SHUKLA_CHATURTHI", "SHUKLA_PANCHAMI", "SHUKLA_SHASHTHI", "SHUKLA_SAPTAMI", "SHUKLA_ASHTAMI", "SHUKLA_NAVAMI", "SHUKLA_DASAMI", "SHUKLA_EKADASHI", "SHUKLA_DVADASHI", "SHUKLA_TRAYODASHI", "SHUKLA_CHATURDASHI", "PAURNAMI", "KRISHNA_PRATHAMA", "KRISHNA_DVITIYA", "KRISHNA_TRITIYA", "KRISHNA_CHATURTHI", "KRISHNA_PANCHAMI", "KRISHNA_SHASHTHI", "KRISHNA_SAPTAMI", "KRISHNA_ASHTAMI", "KRISHNA_NAVAMI", "KRISHNA_DASAMI", "KRISHNA_EKADASHI", "KRISHNA_DVADASHI", "KRISHNA_TRAYODASHI", "KRISHNA_CHATURDASHI", "AMAVASYA"];
const NAKSHATRA_SEQUENCE = ["ASVINI", "BHARANI", "KRTTIKA", "ROHINI", "MRGASIRSA", "ARDRA", "PUNARVASU", "PUSYA", "ASLESA", "MAGHA", "PURVAPHALGUNI", "UTTARAPHALGUNI", "HASTA", "CITRA", "SVATI", "VISAKHA", "ANURADHA", "JYESHTHA", "MULA", "PURVASADHA", "UTTARASADHA", "SRAVANA", "DHANISTHA", "SATABHISAJ", "PURVABHADRAPADA", "UTTARABHADRAPADA", "REVATI"];
const TAMIL_TITHI: Record<string, string> = { SHUKLA_PRATHAMA: "சுக்ல பிரதமை", SHUKLA_DVITIYA: "சுக்ல துவிதியை", SHUKLA_TRITIYA: "சுக்ல திரிதியை", SHUKLA_CHATURTHI: "சுக்ல சதுர்த்தி", SHUKLA_PANCHAMI: "சுக்ல பஞ்சமி", SHUKLA_SHASHTHI: "சுக்ல ஷஷ்டி", SHUKLA_SAPTAMI: "சுக்ல சப்தமி", SHUKLA_ASHTAMI: "சுக்ல அஷ்டமி", SHUKLA_NAVAMI: "சுக்ல நவமி", SHUKLA_DASAMI: "சுக்ல தசமி", SHUKLA_EKADASHI: "சுக்ல ஏகாதசி", SHUKLA_DVADASHI: "சுக்ல துவாதசி", SHUKLA_TRAYODASHI: "சுக்ல திரயோதசி", SHUKLA_CHATURDASHI: "சுக்ல சதுர்த்தசி", PAURNAMI: "பௌர்ணமி", KRISHNA_PRATHAMA: "கிருஷ்ண பிரதமை", KRISHNA_DVITIYA: "கிருஷ்ண துவிதியை", KRISHNA_TRITIYA: "கிருஷ்ண திரிதியை", KRISHNA_CHATURTHI: "கிருஷ்ண சதுர்த்தி", KRISHNA_PANCHAMI: "கிருஷ்ண பஞ்சமி", KRISHNA_SHASHTHI: "கிருஷ்ண ஷஷ்டி", KRISHNA_SAPTAMI: "கிருஷ்ண சப்தமி", KRISHNA_ASHTAMI: "கிருஷ்ண அஷ்டமி", KRISHNA_NAVAMI: "கிருஷ்ண நவமி", KRISHNA_DASAMI: "கிருஷ்ண தசமி", KRISHNA_EKADASHI: "கிருஷ்ண ஏகாதசி", KRISHNA_DVADASHI: "கிருஷ்ண துவாதசி", KRISHNA_TRAYODASHI: "கிருஷ்ண திரயோதசி", KRISHNA_CHATURDASHI: "கிருஷ்ண சதுர்த்தசி", AMAVASYA: "அமாவாசை" };
const TAMIL_NAKSHATRA: Record<string, string> = { ASVINI: "அசுவினி", BHARANI: "பரணி", KRTTIKA: "கார்த்திகை", ROHINI: "ரோகிணி", MRGASIRSA: "மிருகசீரிஷம்", ARDRA: "திருவாதிரை", PUNARVASU: "புனர்பூசம்", PUSYA: "பூஷம்", ASLESA: "ஆயில்யம்", MAGHA: "மகம்", PURVAPHALGUNI: "பூரம்", UTTARAPHALGUNI: "உத்திரம்", HASTA: "ஹஸ்தம்", CITRA: "சித்திரை", SVATI: "சுவாதி", VISAKHA: "விசாகம்", ANURADHA: "அனுஷம்", JYESHTHA: "கேட்டை", MULA: "மூலம்", PURVASADHA: "பூராடம்", UTTARASADHA: "உத்திராடம்", SRAVANA: "திருவோணம்", DHANISTHA: "அவிட்டம்", SATABHISAJ: "சதயம்", PURVABHADRAPADA: "பூரட்டாதி", UTTARABHADRAPADA: "உத்திரட்டாதி", REVATI: "ரேவதி" };
const TAMIL_WEEKDAY: Record<string, string> = { SUNDAY: "ஞாயிறு", MONDAY: "திங்கள்", TUESDAY: "செவ்வாய்", WEDNESDAY: "புதன்", THURSDAY: "வியாழன்", FRIDAY: "வெள்ளி", SATURDAY: "சனி" };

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

function formatToken(value?: string, tamil = false): string {
  if (!value) return "—";
  if (tamil && TAMIL_TITHI[value]) return TAMIL_TITHI[value];
  if (tamil && TAMIL_NAKSHATRA[value]) return TAMIL_NAKSHATRA[value];
  return value.toLocaleLowerCase("en-IN").split("_").map((part) => part ? `${part[0].toLocaleUpperCase("en-IN")}${part.slice(1)}` : part).join(" ");
}

function formatWeekday(value?: string, tamil = false): string {
  if (!value) return "—";
  return tamil ? TAMIL_WEEKDAY[value] ?? value : value;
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

function TransitionLine({ label, start, end, previous, next, selectedDate, tamil }: { label: string; start?: string; end?: string; previous?: string; next?: string; selectedDate: string; tamil: boolean }) {
  return <div className="transition-line"><div className="transition-sequence"><span>{tamil ? "முந்தையது" : "Previous"}: {formatToken(previous, tamil)}</span><strong>{tamil ? "தற்போதையது" : "Current"}: {label}</strong><span>{tamil ? "அடுத்தது" : "Next"}: {formatToken(next, tamil)}</span></div><span className="transition-window" title={`${start ?? "Not supplied"} → ${end ?? "Not supplied"}`}><span className={`transition-time ${transitionTone(start, selectedDate)}`}>{formatTransition(start, selectedDate)}</span><span className="transition-arrow" aria-hidden="true"> → </span><span className={`transition-time ${transitionTone(end, selectedDate)}`}>{formatTransition(end, selectedDate)}</span></span></div>;
}

type DayTimelineItem = { time: string; label: string; icon: string; tone?: "boundary" | "window" };

function localClock(value: string | undefined, selectedDate: string): string | undefined {
  const match = value?.match(/^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2})/);
  return match?.[1] === selectedDate ? match[2] : undefined;
}

function clockMinutes(value: string | undefined): number | undefined {
  const match = value?.match(/^(\d{2}):(\d{2})$/);
  return match ? Number(match[1]) * 60 + Number(match[2]) : undefined;
}

function dayOffset(value: string, anchor: string): number {
  return Math.round((Date.parse(`${value}T00:00:00Z`) - Date.parse(`${anchor}T00:00:00Z`)) / 86_400_000);
}

function ganttPercent(value: string | undefined, valueDate: string, start: string | undefined, startDate: string, end: string | undefined, endDate: string, endExtraMinutes = 120): number {
  const point = clockMinutes(value);
  const first = clockMinutes(start);
  const last = clockMinutes(end);
  if (point === undefined || first === undefined || last === undefined) return 0;
  const pointMinutes = dayOffset(valueDate, startDate) * 1440 + point;
  const endMinutes = dayOffset(endDate, startDate) * 1440 + last + endExtraMinutes;
  return Math.min(100, Math.max(0, ((pointMinutes - first) / (endMinutes - first)) * 100));
}

function GanttLane({ label, current, next, transition, transitionPercent, start, end, startPercent, endPercent, tone = "blue", tamil }: { label: string; current: string; next?: string; transition?: string; transitionPercent?: number; start?: string; end?: string; startPercent?: number; endPercent?: number; tone?: "blue" | "purple" | "green" | "amber"; tamil: boolean }) {
  const hasTransition = transitionPercent !== undefined && next;
  const windowStart = startPercent ?? 0;
  const windowEnd = endPercent ?? 100;
  return <div className={`gantt-lane gantt-lane-${tone}`}>
    <strong>{label}</strong>
    <div className="gantt-lane-body">
      <div className="gantt-track-wrap">
        <div className="gantt-track" aria-label={`${current}${next ? ` to ${next}` : ""}`}>
          <span className="gantt-segment current" style={{ width: `${hasTransition ? transitionPercent : 100}%` }}>{current}</span>
          {hasTransition && <span className="gantt-segment next" style={{ left: `${transitionPercent}%`, width: `${100 - (transitionPercent ?? 0)}%` }}>{next}</span>}
          {hasTransition && <span className="gantt-marker" style={{ left: `${transitionPercent}%` }} />}
          {start && <span className="gantt-window" style={{ left: `${windowStart}%`, width: `${Math.max(0, windowEnd - windowStart)}%` }}>{start}{end ? `–${end}` : ""}</span>}
        </div>
        {hasTransition && <span className="gantt-transition-label" style={{ left: `${transitionPercent}%` }}>{transition}</span>}
      </div>
      <div className="gantt-labels"><span><small>{tamil ? "தற்போது" : "Current"}</small>{current}</span>{next && <span><small>{tamil ? "அடுத்து" : "Next"}</small>{next}</span>}</div>
    </div>
  </div>;
}

function DayTimeline({ row, tamil, nextTithi, nextNakshatra, previousDaySunset, previousDayDate, nextDaySunrise, nextDayDate }: { row: PanchangamDateRecord; tamil: boolean; nextTithi?: string; nextNakshatra?: string; previousDaySunset?: string; previousDayDate: string; nextDaySunrise?: string; nextDayDate: string }) {
  const items: DayTimelineItem[] = [];
  const add = (time: string | undefined, label: string, icon: string, tone?: DayTimelineItem["tone"]) => { if (time) items.push({ time, label, icon, tone }); };
  add(row.sunriseLocal, tamil ? "சூரிய உதயம்" : "Sunrise", "☀");
  const tithiEnd = localClock(row.tithiEndLocal, row.gregorianDate);
  const nakshatraEnd = localClock(row.nakshatraEndLocal, row.gregorianDate);
  const tithiEndPercent = ganttPercent(tithiEnd, row.gregorianDate, previousDaySunset, previousDayDate, nextDaySunrise, nextDayDate);
  const nakshatraEndPercent = ganttPercent(nakshatraEnd, row.gregorianDate, previousDaySunset, previousDayDate, nextDaySunrise, nextDayDate);
  const windowPercent = (value: string | undefined) => ganttPercent(value, row.gregorianDate, previousDaySunset, previousDayDate, nextDaySunrise, nextDayDate);
  const windowRange = (value?: string) => { const decoded = decodeWindow(value); return { start: decoded?.startLocal, end: decoded?.endLocal, startPercent: windowPercent(decoded?.startLocal), endPercent: windowPercent(decoded?.endLocal) }; };
  const rahu = windowRange(row.rahuKalamJSON);
  const yamagandam = windowRange(row.yamagandamJSON);
  const gulika = windowRange(row.gulikaKalamJSON);
  add(tithiEnd, tamil ? `${formatToken(row.tithi, tamil)} முடிந்து ${formatToken(nextTithi, tamil)} தொடங்கும்` : `${formatToken(row.tithi, tamil)} ends; ${formatToken(nextTithi, tamil)} begins`, "◑", "boundary");
  add(nakshatraEnd, tamil ? `${formatToken(row.nakshatra, tamil)} முடிந்து ${formatToken(nextNakshatra, tamil)} தொடங்கும்` : `${formatToken(row.nakshatra, tamil)} ends; ${formatToken(nextNakshatra, tamil)} begins`, "✧", "boundary");
  const windows: Array<[string | undefined, string | undefined, string, string]> = [[decodeWindow(row.rahuKalamJSON)?.startLocal, decodeWindow(row.rahuKalamJSON)?.endLocal, tamil ? "ராகு காலம்" : "Rahu Kalam", "◒"], [decodeWindow(row.yamagandamJSON)?.startLocal, decodeWindow(row.yamagandamJSON)?.endLocal, tamil ? "எமகண்டம்" : "Yamagandam", "◒"], [decodeWindow(row.gulikaKalamJSON)?.startLocal, decodeWindow(row.gulikaKalamJSON)?.endLocal, tamil ? "குளிகை" : "Gulika Kalam", "◒"]];
  windows.forEach(([start, end, label, icon]) => { if (start) add(start, `${label}${end ? ` · ${start}–${end}` : ""}`, icon, "window"); });
  add(row.sunsetLocal, tamil ? "சூரிய அஸ்தமனம்" : "Sunset", "☾");
  items.sort((left, right) => left.time.localeCompare(right.time));
  return <section className="panchangam-detail-block day-timeline-block" aria-label={tamil ? "நாள் காலவரிசை" : "Day timeline"}>
    <div className="section-heading"><h3>{tamil ? "☀ நாள் காலவரிசை / Day timeline" : "☀ Day timeline"}</h3><span className="status-badge">{tamil ? "மூல நேரங்கள்" : "SOURCE TIMES"}</span></div>
    <div className="timeline-current" aria-label={tamil ? "தற்போதைய நிலை" : "Current state"}>
      <div className="timeline-current-heading">{tamil ? "இன்றைய நிலை" : "Current at sunrise"}<span>{row.sunriseLocal ?? "—"}</span></div>
      <div className="day-gantt" style={{ "--gantt-sunrise": row.sunriseLocal ?? "06:00", "--gantt-sunset": nextDaySunrise ?? "06:00" } as CSSProperties}>
        <div className="gantt-axis"><span>{previousDaySunset ?? "—"}</span><span>{row.sunriseLocal ?? "—"}</span><span>{nextDaySunrise ? `+2h · ${nextDaySunrise}` : "—"}</span></div>
        <div className="gantt-lanes">
          <GanttLane label={tamil ? "திதி" : "Tithi"} current={formatToken(row.tithi, tamil)} next={formatToken(nextTithi, tamil)} transition={tithiEnd} transitionPercent={tithiEnd ? tithiEndPercent : undefined} tone="purple" tamil={tamil} />
          <GanttLane label={tamil ? "நட்சத்திரம்" : "Nakshatra"} current={formatToken(row.nakshatra, tamil)} next={formatToken(nextNakshatra, tamil)} transition={nakshatraEnd} transitionPercent={nakshatraEnd ? nakshatraEndPercent : undefined} tone="blue" tamil={tamil} />
          <GanttLane label={tamil ? "யோகம்" : "Yoga"} current={formatToken(row.yoga, tamil)} tone="green" tamil={tamil} />
          <GanttLane label={tamil ? "கரணம்" : "Karana"} current={formatToken(row.karana, tamil)} tone="amber" tamil={tamil} />
          <div className="gantt-lane gantt-lane-windows"><strong>{tamil ? "தவிர்க்கவும்" : "Avoid"}</strong><div className="gantt-lane-body"><div className="gantt-window-track"><span className="gantt-window-block rahu" style={{ left: `${rahu.startPercent}%`, width: `${rahu.endPercent - rahu.startPercent}%` }}>{tamil ? "ராகு" : "Rahu"}<small>{rahu.start}–{rahu.end}</small></span><span className="gantt-window-block yama" style={{ left: `${yamagandam.startPercent}%`, width: `${yamagandam.endPercent - yamagandam.startPercent}%` }}>{tamil ? "எமகண்டம்" : "Yama"}<small>{yamagandam.start}–{yamagandam.end}</small></span><span className="gantt-window-block gulika" style={{ left: `${gulika.startPercent}%`, width: `${gulika.endPercent - gulika.startPercent}%` }}>{tamil ? "குளிகை" : "Gulika"}<small>{gulika.start}–{gulika.end}</small></span></div></div></div>
        </div>
      </div>
    </div>
    <p className="timeline-subheading">{tamil ? "இன்றைய மாற்றங்கள்" : "Today’s changes"}</p>
    <div className="day-timeline">{items.map((item) => <div className={`day-timeline-item ${item.tone ?? ""}`} key={`${item.time}-${item.label}`}><span className="day-timeline-icon" aria-hidden="true">{item.icon}</span><time>{item.time}</time><span>{item.label}</span></div>)}</div>
  </section>;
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
      <div className="panchangam-controls"><label>{tamil ? "தேதி" : "View date"}<input aria-label="Panchangam date" type="date" min={ordered[0].gregorianDate} max={ordered.at(-1)?.gregorianDate} value={row.gregorianDate} onChange={(event) => setSelectedDate(event.target.value)} /></label><div className="row-actions"><button type="button" className="secondary icon-button" aria-label={tamil ? "முந்தைய நாள்" : "Previous day"} title={tamil ? "முந்தைய நாள்" : "Previous day"} onClick={() => moveDate(-1)} disabled={selectedIndex === 0}><span aria-hidden="true">←</span></button><button type="button" className="secondary icon-button" aria-label={tamil ? "அடுத்த நாள்" : "Next day"} title={tamil ? "அடுத்த நாள்" : "Next day"} onClick={() => moveDate(1)} disabled={selectedIndex === ordered.length - 1}><span aria-hidden="true">→</span></button></div></div>
      <div className="panchangam-grid">
        <div><small>{tamil ? "கிரிகோரியன் தேதி" : "Gregorian date"}</small><strong>{formatDate(row.gregorianDate)}</strong></div>
        <div><small>{tamil ? "வாரம்" : "Vara"}</small><strong>{formatWeekday(row.vara, tamil)}</strong></div>
        <div><small>திதி / Tithi</small><strong>{formatToken(row.tithi, tamil)}</strong></div>
        <div><small>நட்சத்திரம் / Nakshatra</small><strong>{formatToken(row.nakshatra, tamil)}</strong></div>
        <div><small>சூரிய உதயம் / Sunrise</small><strong>{row.sunriseLocal ?? "—"}</strong></div>
        <div><small>சூரிய அஸ்தமனம் / Sunset</small><strong>{row.sunsetLocal ?? "—"}</strong></div>
      </div>
      <div className="panchangam-detail-grid">
        <div className="panchangam-detail-block"><h3>{tamil ? "திதி மாற்றம் / Tithi transition" : "Tithi transition"}</h3><TransitionLine label={formatToken(row.tithi, tamil)} previous={previousTithi} next={nextTithi} start={row.tithiStartLocal} end={row.tithiEndLocal} selectedDate={row.gregorianDate} tamil={tamil} /></div>
        <div className="panchangam-detail-block"><h3>{tamil ? "நட்சத்திர மாற்றம் / Nakshatra transition" : "Nakshatra transition"}</h3><TransitionLine label={formatToken(row.nakshatra, tamil)} previous={previousNakshatra} next={nextNakshatra} start={row.nakshatraStartLocal} end={row.nakshatraEndLocal} selectedDate={row.gregorianDate} tamil={tamil} /></div>
      </div>
      <DayTimeline row={row} nextTithi={nextTithi} nextNakshatra={nextNakshatra} previousDaySunset={ordered[selectedIndex - 1]?.sunsetLocal} previousDayDate={ordered[selectedIndex - 1]?.gregorianDate ?? row.gregorianDate} nextDaySunrise={ordered[selectedIndex + 1]?.sunriseLocal} nextDayDate={ordered[selectedIndex + 1]?.gregorianDate ?? row.gregorianDate} tamil={tamil} />
      <div className="panchangam-detail-block sankalpam-block"><div className="section-heading"><h3>{tamil ? "சங்கல்பம் · Sankalpam" : "Sankalpam context"}</h3><span className="status-badge">{tamil ? "மூலத் தகவல்" : "SOURCE CONTEXT"}</span></div><p className="muted">{tamil ? "சங்கல்பம் தயாரிக்க இந்த பஞ்சாங்கச் சூழலைப் பயன்படுத்தவும். முழு சடங்கு உரை நோக்கம் / பிரயோகத்தைப் பொறுத்தது." : "Use this Panchanga context when preparing a ceremony-specific Sankalpam. Exact ritual wording remains purpose/prayoga-specific."}</p><div className="sankalpam-fields"><span><small>{tamil ? "சந்திர மாதம் / Lunar Māsa" : "Lunar Māsa"}</small><strong>{row.masa || (tamil ? "மூலத்தில் இல்லை" : "Not supplied by source")}</strong></span><span><small>{tamil ? "சூரிய மாதம் / Solar Māsa" : "Solar Māsa"}</small><strong>{row.solarMasa || "—"}</strong></span><span><small>{tamil ? "தமிழ் மாதம் / Tamil Māsa" : "Tamil Māsa"}</small><strong>{row.tamilMasa || "—"}</strong></span><span><small>{tamil ? "பக்ஷம் / Paksha" : "Paksha"}</small><strong>{row.paksha || "—"}</strong></span><span><small>{tamil ? "வாரம் / Vara" : "Vara"}</small><strong>{formatWeekday(row.vara, tamil)}</strong></span><span><small>{tamil ? "திதி / Tithi" : "Tithi"}</small><strong>{formatToken(row.tithi, tamil)}</strong></span><span><small>{tamil ? "நட்சத்திரம் / Nakshatra" : "Nakshatra"}</small><strong>{formatToken(row.nakshatra, tamil)}</strong></span><span><small>{tamil ? "யோகம் / Yoga" : "Yoga"}</small><strong>{formatToken(row.yoga, tamil)}</strong></span><span><small>{tamil ? "கரணம் / Karaṇa" : "Karana"}</small><strong>{formatToken(row.karana, tamil)}</strong></span><span><small>{tamil ? "இடம் / Place · timezone" : "Place · timezone"}</small><strong>Thanjavur · {row.timezone}</strong></span></div></div>
      <div className="panchangam-windows"><WindowLine label="Rahu Kalam" value={row.rahuKalamJSON} /><WindowLine label="Yamagandam" value={row.yamagandamJSON} /><WindowLine label="Gulika Kalam" value={row.gulikaKalamJSON} /></div>
      <p className="muted">Source: {row.sourceLabel ?? "Vakya Panchangam"} · {row.sourceVersion}{row.sourceRevision ? ` · revision ${row.sourceRevision}` : ""}{row.verified ? " · verified" : " · awaiting review"}</p>
      <div className="panchangam-timeline" aria-label="Panchangam timeline"><div className="timeline-heading"><small>{tamil ? "அருகிலுள்ள தேதிகள் / Nearby dates" : "Nearby dates"}</small><span>{selectedIndex + 1} of {ordered.length}</span></div>{timeline.map((date) => <button type="button" key={date.id} className={date.gregorianDate === row.gregorianDate ? "timeline-day active" : "timeline-day"} onClick={() => setSelectedDate(date.gregorianDate)}><strong>{formatDate(date.gregorianDate)}</strong><span>{formatToken(date.tithi, tamil) || "Tithi pending"}</span><span>{formatToken(date.nakshatra, tamil) || "Nakshatra pending"}</span></button>)}</div>
    </>}
  </section>;
}
