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

export function PanchangamOverview({ dates }: { dates: PanchangamDateRecord[] }) {
  const row = dates[0];
  return <section className="panel" data-testid="panchangam-overview">
    <div className="section-heading"><div><p className="eyebrow">Curated daily reference</p><h2>Panchangam</h2></div><span className="status-badge">Thanjavur</span></div>
    <p className="muted">Source-driven Panchangam for Thanjavur, Tamil Nadu · Asia/Kolkata. Dates are imported from the maintained source; the browser does not calculate them.</p>
    {!row ? <p className="muted">No Panchangam rows are available in the authorized cache yet.</p> : <>
      <div className="panchangam-grid">
        <div><small>Gregorian date</small><strong>{row.gregorianDate}</strong></div>
        <div><small>Vara</small><strong>{row.vara ?? "—"}</strong></div>
        <div><small>Tithi</small><strong>{row.tithi ?? "—"}</strong></div>
        <div><small>Nakshatra</small><strong>{row.nakshatra ?? "—"}</strong></div>
        <div><small>Sunrise</small><strong>{row.sunriseLocal ?? "—"}</strong></div>
        <div><small>Sunset</small><strong>{row.sunsetLocal ?? "—"}</strong></div>
      </div>
      <div className="panchangam-windows"><WindowLine label="Rahu Kalam" value={row.rahuKalamJSON} /><WindowLine label="Yamagandam" value={row.yamagandamJSON} /><WindowLine label="Gulika Kalam" value={row.gulikaKalamJSON} /></div>
      <p className="muted">Source: {row.sourceLabel ?? "Curated source"} · {row.sourceVersion}{row.sourceRevision ? ` · revision ${row.sourceRevision}` : ""}</p>
    </>}
  </section>;
}
