export type PanchangamImportRow = Record<string, unknown>;

function value(row: PanchangamImportRow, camel: string, sheet: string): unknown {
  return row[camel] ?? row[sheet];
}

export function parsePanchangamRows(raw: string): PanchangamImportRow[] {
  let parsed: unknown;
  try {
    parsed = JSON.parse(raw);
  } catch {
    throw new Error("Panchangam rows must be valid JSON");
  }
  if (!Array.isArray(parsed)) throw new Error("Panchangam rows must be a JSON array");
  const dates = new Set<string>();
  return parsed.map((item, index) => {
    if (!item || typeof item !== "object" || Array.isArray(item)) throw new Error(`Panchangam row ${index + 1} must be an object`);
    const row = item as PanchangamImportRow;
    const date = value(row, "gregorianDate", "GregorianDate");
    const sourceLabel = value(row, "sourceLabel", "SourceLabel");
    const sourceVersion = value(row, "sourceVersion", "SourceVersion");
    if (typeof date !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(date)) throw new Error(`Panchangam row ${index + 1}: GregorianDate must be YYYY-MM-DD`);
    if (dates.has(date)) throw new Error(`Panchangam row ${index + 1}: duplicate GregorianDate ${date}`);
    if (typeof sourceLabel !== "string" || !sourceLabel.trim()) throw new Error(`Panchangam row ${index + 1}: SourceLabel is required`);
    if (typeof sourceVersion !== "string" || !sourceVersion.trim()) throw new Error(`Panchangam row ${index + 1}: SourceVersion is required`);
    dates.add(date);
    return row;
  });
}

export function summarizePanchangamRows(rows: PanchangamImportRow[]) {
  const sourceLabels = [...new Set(rows.map((row) => String(value(row, "sourceLabel", "SourceLabel"))))].sort();
  const sourceVersions = [...new Set(rows.map((row) => String(value(row, "sourceVersion", "SourceVersion"))))].sort();
  const profileIds = [...new Set(rows.map((row) => {
    const provenance = row.provenance;
    return provenance && typeof provenance === "object" && !Array.isArray(provenance) && typeof (provenance as Record<string, unknown>).locationProfileId === "string"
      ? String((provenance as Record<string, unknown>).locationProfileId)
      : String(row.locationProfileId ?? "");
  }).filter(Boolean))].sort();
  const dates = rows.map((row) => String(value(row, "gregorianDate", "GregorianDate"))).sort();
  return { sourceLabels, sourceVersions, profileIds, startDate: dates[0] ?? "", endDate: dates.at(-1) ?? "", count: rows.length };
}
