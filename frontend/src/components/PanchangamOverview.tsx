import { useMemo, useState } from "react";
import type { PanchangamDateRecord } from "../db/database";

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

function formatTransition(value?: string): string {
  if (!value) return "Not supplied by source";
  const match = value.match(/^(\d{4})-(\d{2})-(\d{2})T(\d{2}:\d{2})/);
  return match ? `${match[3]}-${match[2]}-${match[1]} · ${match[4]}` : value;
}

function TransitionLine({ label, start, end }: { label: string; start?: string; end?: string }) {
  return <div className="transition-line"><strong>{label}</strong><span>{formatTransition(start)} → {formatTransition(end)}</span></div>;
}

export function PanchangamOverview({ dates }: { dates: PanchangamDateRecord[] }) {
  const ordered = useMemo(() => [...dates].sort((left, right) => left.gregorianDate.localeCompare(right.gregorianDate)), [dates]);
  const [selectedDate, setSelectedDate] = useState(ordered[0]?.gregorianDate ?? "");
  const activeDate = ordered.some((date) => date.gregorianDate === selectedDate) ? selectedDate : ordered[0]?.gregorianDate ?? "";
  const selectedIndex = Math.max(0, ordered.findIndex((date) => date.gregorianDate === activeDate));
  const row = ordered[selectedIndex];
  const timeline = ordered.slice(Math.max(0, selectedIndex - 2), Math.min(ordered.length, selectedIndex + 3));
  const moveDate = (offset: number) => {
    const next = Math.min(Math.max(selectedIndex + offset, 0), ordered.length - 1);
    if (ordered[next]) setSelectedDate(ordered[next].gregorianDate);
  };
  return <section className="panel" data-testid="panchangam-overview">
    <div className="section-heading"><div><p className="eyebrow">Vakya source · curated daily reference</p><h2>Panchangam</h2></div><span className="status-badge">VAKYA · Thanjavur</span></div>
    <p className="muted">Vakya Panchangam for Thanjavur, Tamil Nadu · Asia/Kolkata. Dates and transitions come from the imported source; the browser does not calculate them.</p>
    {!row ? <p className="muted">No Vakya Panchangam rows are available in the authorized cache yet.</p> : <>
      <div className="panchangam-controls"><label>View date<input aria-label="Panchangam date" type="date" min={ordered[0].gregorianDate} max={ordered.at(-1)?.gregorianDate} value={row.gregorianDate} onChange={(event) => setSelectedDate(event.target.value)} /></label><div className="row-actions"><button type="button" className="secondary" onClick={() => moveDate(-1)} disabled={selectedIndex === 0}>Previous day</button><button type="button" className="secondary" onClick={() => moveDate(1)} disabled={selectedIndex === ordered.length - 1}>Next day</button></div></div>
      <div className="panchangam-grid">
        <div><small>Gregorian date</small><strong>{row.gregorianDate}</strong></div>
        <div><small>Vara</small><strong>{row.vara ?? "—"}</strong></div>
        <div><small>Tithi</small><strong>{row.tithi ?? "—"}</strong></div>
        <div><small>Nakshatra</small><strong>{row.nakshatra ?? "—"}</strong></div>
        <div><small>Sunrise</small><strong>{row.sunriseLocal ?? "—"}</strong></div>
        <div><small>Sunset</small><strong>{row.sunsetLocal ?? "—"}</strong></div>
      </div>
      <div className="panchangam-detail-grid">
        <div className="panchangam-detail-block"><h3>Tithi transition</h3><TransitionLine label={row.tithi ?? "Tithi"} start={row.tithiStartLocal} end={row.tithiEndLocal} /></div>
        <div className="panchangam-detail-block"><h3>Nakshatra transition</h3><TransitionLine label={row.nakshatra ?? "Nakshatra"} start={row.nakshatraStartLocal} end={row.nakshatraEndLocal} /></div>
      </div>
      <div className="panchangam-detail-block sankalpam-block"><div className="section-heading"><h3>Sankalpam context</h3><span className="status-badge">SOURCE CONTEXT</span></div><p className="muted">Use this Panchanga context when preparing a ceremony-specific Sankalpam. Exact ritual wording remains purpose/prayoga-specific and is not generated automatically.</p><div className="sankalpam-fields"><span><small>Māsa</small><strong>{row.masa || "Not supplied by source"}</strong></span><span><small>Paksha</small><strong>{row.paksha || "—"}</strong></span><span><small>Vara</small><strong>{row.vara || "—"}</strong></span><span><small>Tithi</small><strong>{row.tithi || "—"}</strong></span><span><small>Nakshatra</small><strong>{row.nakshatra || "—"}</strong></span><span><small>Yoga</small><strong>{row.yoga || "—"}</strong></span><span><small>Karaṇa</small><strong>{row.karana || "—"}</strong></span><span><small>Place / timezone</small><strong>Thanjavur · {row.timezone}</strong></span></div></div>
      <div className="panchangam-windows"><WindowLine label="Rahu Kalam" value={row.rahuKalamJSON} /><WindowLine label="Yamagandam" value={row.yamagandamJSON} /><WindowLine label="Gulika Kalam" value={row.gulikaKalamJSON} /></div>
      <p className="muted">Source: {row.sourceLabel ?? "Vakya Panchangam"} · {row.sourceVersion}{row.sourceRevision ? ` · revision ${row.sourceRevision}` : ""}{row.verified ? " · verified" : " · awaiting review"}</p>
      <div className="panchangam-timeline" aria-label="Panchangam timeline"><div className="timeline-heading"><small>Nearby dates</small><span>{selectedIndex + 1} of {ordered.length}</span></div>{timeline.map((date) => <button type="button" key={date.id} className={date.gregorianDate === row.gregorianDate ? "timeline-day active" : "timeline-day"} onClick={() => setSelectedDate(date.gregorianDate)}><strong>{date.gregorianDate}</strong><span>{date.tithi || "Tithi pending"}</span><span>{date.nakshatra || "Nakshatra pending"}</span></button>)}</div>
    </>}
  </section>;
}
