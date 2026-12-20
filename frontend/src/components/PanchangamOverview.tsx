import { useEffect, useMemo, useState, type CSSProperties } from "react";
import type { PanchangamDateRecord } from "../db/database";
import { solarMonthIndex } from "../domain/panchangamVisualization";
import { KalaCakra, MechanicalPanchangam, RecitationMode, type PanchangamViewMode } from "./PanchangamVisualizations";

type PanchangamLanguage = "ta" | "en";

const TITHI_SEQUENCE = ["SHUKLA_PRATHAMA", "SHUKLA_DVITIYA", "SHUKLA_TRITIYA", "SHUKLA_CHATURTHI", "SHUKLA_PANCHAMI", "SHUKLA_SHASHTHI", "SHUKLA_SAPTAMI", "SHUKLA_ASHTAMI", "SHUKLA_NAVAMI", "SHUKLA_DASAMI", "SHUKLA_EKADASHI", "SHUKLA_DVADASHI", "SHUKLA_TRAYODASHI", "SHUKLA_CHATURDASHI", "PAURNAMI", "KRISHNA_PRATHAMA", "KRISHNA_DVITIYA", "KRISHNA_TRITIYA", "KRISHNA_CHATURTHI", "KRISHNA_PANCHAMI", "KRISHNA_SHASHTHI", "KRISHNA_SAPTAMI", "KRISHNA_ASHTAMI", "KRISHNA_NAVAMI", "KRISHNA_DASAMI", "KRISHNA_EKADASHI", "KRISHNA_DVADASHI", "KRISHNA_TRAYODASHI", "KRISHNA_CHATURDASHI", "AMAVASYA"];
const NAKSHATRA_SEQUENCE = ["ASVINI", "BHARANI", "KRTTIKA", "ROHINI", "MRGASIRSA", "ARDRA", "PUNARVASU", "PUSYA", "ASLESA", "MAGHA", "PURVAPHALGUNI", "UTTARAPHALGUNI", "HASTA", "CITRA", "SVATI", "VISAKHA", "ANURADHA", "JYESHTHA", "MULA", "PURVASADHA", "UTTARASADHA", "SRAVANA", "DHANISTHA", "SATABHISAJ", "PURVABHADRAPADA", "UTTARABHADRAPADA", "REVATI"];
const TAMIL_TITHI: Record<string, string> = { SHUKLA_PRATHAMA: "சுக்ல பிரதமை", SHUKLA_DVITIYA: "சுக்ல துவிதியை", SHUKLA_TRITIYA: "சுக்ல திரிதியை", SHUKLA_CHATURTHI: "சுக்ல சதுர்த்தி", SHUKLA_PANCHAMI: "சுக்ல பஞ்சமி", SHUKLA_SHASHTHI: "சுக்ல ஷஷ்டி", SHUKLA_SAPTAMI: "சுக்ல சப்தமி", SHUKLA_ASHTAMI: "சுக்ல அஷ்டமி", SHUKLA_NAVAMI: "சுக்ல நவமி", SHUKLA_DASAMI: "சுக்ல தசமி", SHUKLA_EKADASHI: "சுக்ல ஏகாதசி", SHUKLA_DVADASHI: "சுக்ல துவாதசி", SHUKLA_TRAYODASHI: "சுக்ல திரயோதசி", SHUKLA_CHATURDASHI: "சுக்ல சதுர்த்தசி", PAURNAMI: "பௌர்ணமி", KRISHNA_PRATHAMA: "கிருஷ்ண பிரதமை", KRISHNA_DVITIYA: "கிருஷ்ண துவிதியை", KRISHNA_TRITIYA: "கிருஷ்ண திரிதியை", KRISHNA_CHATURTHI: "கிருஷ்ண சதுர்த்தி", KRISHNA_PANCHAMI: "கிருஷ்ண பஞ்சமி", KRISHNA_SHASHTHI: "கிருஷ்ண ஷஷ்டி", KRISHNA_SAPTAMI: "கிருஷ்ண சப்தமி", KRISHNA_ASHTAMI: "கிருஷ்ண அஷ்டமி", KRISHNA_NAVAMI: "கிருஷ்ண நவமி", KRISHNA_DASAMI: "கிருஷ்ண தசமி", KRISHNA_EKADASHI: "கிருஷ்ண ஏகாதசி", KRISHNA_DVADASHI: "கிருஷ்ண துவாதசி", KRISHNA_TRAYODASHI: "கிருஷ்ண திரயோதசி", KRISHNA_CHATURDASHI: "கிருஷ்ண சதுர்த்தசி", AMAVASYA: "அமாவாசை" };
const TAMIL_NAKSHATRA: Record<string, string> = { ASVINI: "அசுவினி", BHARANI: "பரணி", KRTTIKA: "கார்த்திகை", ROHINI: "ரோகிணி", MRGASIRSA: "மிருகசீரிஷம்", ARDRA: "திருவாதிரை", PUNARVASU: "புனர்பூசம்", PUSYA: "பூஷம்", ASLESA: "ஆயில்யம்", MAGHA: "மகம்", PURVAPHALGUNI: "பூரம்", UTTARAPHALGUNI: "உத்திரம்", HASTA: "ஹஸ்தம்", CITRA: "சித்திரை", SVATI: "சுவாதி", VISAKHA: "விசாகம்", ANURADHA: "அனுஷம்", JYESHTHA: "கேட்டை", MULA: "மூலம்", PURVASADHA: "பூராடம்", UTTARASADHA: "உத்திராடம்", SRAVANA: "திருவோணம்", DHANISTHA: "அவிட்டம்", SATABHISAJ: "சதயம்", PURVABHADRAPADA: "பூரட்டாதி", UTTARABHADRAPADA: "உத்திரட்டாதி", REVATI: "ரேவதி" };
const TAMIL_YOGA: Record<string, string> = { VISKAMBHA: "விஷ்கம்பம்", PRITI: "ப்ரீதி", AYUSMAN: "ஆயுஷ்மான்", SAUBHAGYA: "சௌபாக்யம்", SOBHANA: "ஶோபனம்", ATIGANDA: "அதிகண்டம்", SUKARMA: "சுகர்மம்", DHRITI: "த்ருதி", SULA: "சூலம்", GANDA: "கண்டம்", VRDDHI: "விருத்தி", DHRUVA: "த்ருவம்", VYAGHATA: "வ்யாகாதம்", HARSANA: "ஹர்ஷணம்", VAJRA: "வஜ்ரம்", SIDDHI: "ஸித்தி", VYATIPATA: "வ்யதீபாதம்", VARIYAS: "வரீயான்", PARIGHA: "பரிகம்", SIVA: "சிவம்", SIDDHA: "ஸித்தம்", SADHYA: "சாத்யம்", SUBHA: "ஶுபம்", SHUKLA: "ஶுக்லம்", BRAHMA: "ப்ரஹ்மம்", INDRA: "இந்த்ரம்", VAIDHRTI: "வைத்ருதி" };
const TAMIL_KARANA: Record<string, string> = { BAVA: "பவம்", BALAVA: "பாலவம்", KAULAVA: "கௌலவம்", TAITILA: "தைதிலம்", GARA: "கரஜம்", VANIJA: "வணிஜம்", VISTI: "விஷ்டி", SAKUNI: "சகுனி", CATUSPADA: "சதுஷ்பாதம்", NAGA: "நாகம்", KIMSTUGHNA: "கிம்ஸ்துக்னம்" };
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

function boundaryValue(value: string | undefined, key: string): string | undefined {
  if (!value) return undefined;
  try {
    const parsed = JSON.parse(value) as Record<string, unknown>;
    return typeof parsed[key] === "string" ? parsed[key].match(/T(\d{2}:\d{2})/)?.[1] : undefined;
  } catch {
    return undefined;
  }
}

function boundaryTimestamp(value: string | undefined, key: string): string | undefined {
  if (!value) return undefined;
  try {
    const parsed = JSON.parse(value) as Record<string, unknown>;
    return typeof parsed[key] === "string" && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(parsed[key]) ? parsed[key] : undefined;
  } catch {
    return undefined;
  }
}

function boundaryText(value: string | undefined, key: string): string | undefined {
  if (!value) return undefined;
  try {
    const parsed = JSON.parse(value) as Record<string, unknown>;
    return typeof parsed[key] === "string" ? parsed[key] : undefined;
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
  if (tamil && TAMIL_YOGA[value]) return TAMIL_YOGA[value];
  if (tamil && TAMIL_KARANA[value]) return TAMIL_KARANA[value];
  return value.toLocaleLowerCase("en-IN").split("_").map((part) => part ? `${part[0].toLocaleUpperCase("en-IN")}${part.slice(1)}` : part).join(" ");
}

function formatWeekday(value?: string, tamil = false): string {
  if (!value) return "—";
  return tamil ? TAMIL_WEEKDAY[value] ?? value : value;
}

const SANKALPAM_TITHI: Record<string, string> = { SHUKLA_PRATHAMA: "ப்ரதம்யாம்", SHUKLA_DVITIYA: "த்விதீயாயாம்", SHUKLA_TRITIYA: "த்ரிதீயாயாம்", SHUKLA_CHATURTHI: "சதுர்த்யாம்", SHUKLA_PANCHAMI: "பஞ்சம்யாம்", SHUKLA_SHASHTHI: "ஷஷ்ட்யாம்", SHUKLA_SAPTAMI: "ஸப்தம்யாம்", SHUKLA_ASHTAMI: "அஷ்டம்யாம்", SHUKLA_NAVAMI: "நவம்யாம்", SHUKLA_DASAMI: "தசம்யாம்", SHUKLA_EKADASHI: "ஏகாதஶ்யாம்", SHUKLA_DVADASHI: "த்வாதஶ்யாம்", SHUKLA_TRAYODASHI: "த்ரயோதஶ்யாம்", SHUKLA_CHATURDASHI: "சதுர்தஶ்யாம்", PAURNAMI: "பௌர்ணமாஸ்யாம்", KRISHNA_PRATHAMA: "ப்ரதம்யாம்", KRISHNA_DVITIYA: "த்விதீயாயாம்", KRISHNA_TRITIYA: "த்ரிதீயாயாம்", KRISHNA_CHATURTHI: "சதுர்த்யாம்", KRISHNA_PANCHAMI: "பஞ்சம்யாம்", KRISHNA_SHASHTHI: "ஷஷ்ட்யாம்", KRISHNA_SAPTAMI: "ஸப்தம்யாம்", KRISHNA_ASHTAMI: "அஷ்டம்யாம்", KRISHNA_NAVAMI: "நவம்யாம்", KRISHNA_DASAMI: "தசம்யாம்", KRISHNA_EKADASHI: "ஏகாதஶ்யாம்", KRISHNA_DVADASHI: "த்வாதஶ்யாம்", KRISHNA_TRAYODASHI: "த்ரயோதஶ்யாம்", KRISHNA_CHATURDASHI: "சதுர்தஶ்யாம்", AMAVASYA: "அமாவாஸ்யாம்" };
const SANKALPAM_NAKSHATRA: Record<string, string> = { ASVINI: "அஶ்விநீ", BHARANI: "பரணீ", KRTTIKA: "க்ருத்திகா", ROHINI: "ரோஹிணீ", MRGASIRSA: "ம்ருகஶீர்ஷ", ARDRA: "ஆர்த்ரா", PUNARVASU: "புநர்வஸு", PUSYA: "புஷ்ய", ASLESA: "ஆஶ்லேஷா", MAGHA: "மகா", PURVAPHALGUNI: "பூர்வபல்குணீ", UTTARAPHALGUNI: "உத்தரபல்குணீ", HASTA: "ஹஸ்த", CITRA: "சித்ரா", SVATI: "ஸ்வாதீ", VISAKHA: "விஶாகா", ANURADHA: "அநூராதா", JYESHTHA: "ஜ்யேஷ்டா", MULA: "மூல", PURVASADHA: "பூர்வாஷாடா", UTTARASADHA: "உத்தராஷாடா", SRAVANA: "ச்ரவண", DHANISTHA: "சரவிஷ்டா", SATABHISAJ: "ஶதபிஷக்", PURVABHADRAPADA: "பூர்வபாத்ரபதா", UTTARABHADRAPADA: "உத்தரபாத்ரபதா", REVATI: "ரேவதீ" };
const SANKALPAM_YOGA: Record<string, string> = { VYAGHATA: "வ்யாகாத", VAJRA: "வஜ்ர", SIDDHI: "ஸித்தி", SHUBHA: "ஶுப", ATIGANDA: "அதிகண்ட", SUKARMA: "ஸுகர்ம", DHRUVA: "த்ருவ", HARSHANA: "ஹர்ஷண" };
const SANKALPAM_KARANA: Record<string, string> = { BALAVA: "பாலவ", BAVA: "பவ", KAULAVA: "கௌலவ", TAITILA: "தைதில", GARA: "கர", VANIJA: "வணிஜ", VISHTI: "விஷ்டி", KIMSTUGHNA: "கிம்ஸ்துக்ன" };
const SANKALPAM_VARASA: Record<string, string> = { SUNDAY: "பானு", MONDAY: "இந்து", TUESDAY: "பௌம", WEDNESDAY: "ஸௌம்ய", THURSDAY: "குரு", FRIDAY: "ப்ருகு", SATURDAY: "ஸ்திர" };
const SANKALPAM_MASA: Record<string, string> = { Caitra: "சைத்ர", Vaiśākha: "வைஶாக", Jyeṣṭha: "ஜ்யேஷ்ட", Āṣāḍha: "ஆஷாட", Śrāvaṇa: "ஶ்ராவண", Bhādrapada: "பாத்ரபத", Āśvayuja: "ஆஶ்வயுஜ", Kārttika: "கார்த்திக", Mārgaśīrṣa: "மார்கஶீர்ஷ", Pauṣa: "பௌஷ", Māgha: "மாக", Phālguna: "பால்குண" };
const SANKALPAM_SOLAR_RASI: Record<string, string> = { Cittirai: "மேஷ", Vaikāsi: "வ்ருஷப", Āni: "மிதுன", Ādi: "கடக", Āvaṇi: "சிம்ஹ", Purattāsi: "கன்யா", Aippasi: "துலா", Kārttikai: "வ்ருச்சிக", Mārgaḻi: "தனுர்", Tai: "மகர", Māsi: "கும்ப", Paṅguni: "மீன" };
const SANKALPAM_SOLAR_RASI_BY_INDEX = ["மேஷ", "வ்ருஷப", "மிதுன", "கடக", "சிம்ஹ", "கன்யா", "துலா", "வ்ருச்சிக", "தனுர்", "மகர", "கும்ப", "மீன"];
const SAMVATSARA_NAMES = ["ப்ரபவ", "விபவ", "ஶுக்ல", "ப்ரமோதூத", "ப்ரஜோத்பத்தி", "ஆங்கீரஸ", "ஶ்ரீமுக", "பவ", "யுவ", "தாது", "ஈஶ்வர", "பஹுதான்ய", "ப்ரமாதி", "விக்ரம", "வ்ருஷ", "சித்ரபானு", "ஸ்வபானு", "தாரண", "பார்த்திவ", "வ்யய", "ஸர்வஜித்", "ஸர்வதாரி", "விரோதி", "விக்ருதி", "கர", "நந்தன", "விஜய", "ஜய", "மன்மத", "துர்முகி", "ஹேவிளம்பி", "விளம்பி", "விகாரி", "ஶார்வரி", "ப்லவ", "ஶுபக்ருத்", "ஶோபக்ருத்", "க்ரோதி", "விஶ்வாவஸு", "பராபவ", "ப்லவங்க", "கீலக", "ஸௌம்ய", "ஸாதாரண", "விரோதிக்ருத்", "பரிதாவி", "ப்ரமாதீச", "ஆநந்த", "ராக்ஷஸ", "நள", "பிங்கள", "காளயுக்தி", "ஸித்தார்த்தி", "ரௌத்ரி", "துர்மதி", "துந்துபி", "ருதிரோத்காரி", "ரக்தாக்ஷி", "க்ரோதன", "க்ஷய"];

function localNowFor(date: string): { isDate: boolean; minutes: number } {
  const parts = new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Kolkata", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hour12: false }).formatToParts(new Date());
  const values = Object.fromEntries(parts.filter((part) => part.type !== "literal").map((part) => [part.type, part.value]));
  return { isDate: `${values.year}-${values.month}-${values.day}` === date, minutes: Number(values.hour) * 60 + Number(values.minute) };
}

function todayInThanjavur(): string {
  const parts = new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Kolkata", year: "numeric", month: "2-digit", day: "2-digit" }).formatToParts(new Date());
  const values = Object.fromEntries(parts.filter((part) => part.type !== "literal").map((part) => [part.type, part.value]));
  return `${values.year}-${values.month}-${values.day}`;
}

export function sankalpamPreview(row: PanchangamDateRecord, nextTithi?: string, nextNakshatra?: string, nextYoga?: string, nextKarana?: string): Array<{ text: string; field?: string; active?: boolean }> {
  const paksha = row.paksha === "KRISHNA" ? "க்ருஷ்ண-பக்ஷே" : "ஶுக்ல-பக்ஷே";
  const tithi = SANKALPAM_TITHI[row.tithi ?? ""] ?? `${formatToken(row.tithi, true)}-திதௌ`;
  const nakshatra = SANKALPAM_NAKSHATRA[row.nakshatra ?? ""] ?? formatToken(row.nakshatra, true);
  const yoga = SANKALPAM_YOGA[row.yoga ?? ""] ?? formatToken(row.yoga, true);
  const karana = SANKALPAM_KARANA[row.karana ?? ""] ?? formatToken(row.karana, true);
  const vara = `${SANKALPAM_VARASA[row.vara ?? ""] ?? formatWeekday(row.vara, true)}-வாஸர-யுக்தாயாம்`;
  const solarIndex = solarMonthIndex(row.tamilMasa) ?? solarMonthIndex(row.solarMasa) ?? -1;
  const solarRasi = solarIndex >= 0 ? SANKALPAM_SOLAR_RASI_BY_INDEX[solarIndex] : undefined;
  const masa = row.tamilMasa ? `${solarRasi ?? SANKALPAM_SOLAR_RASI[row.tamilMasa] ?? SANKALPAM_MASA[row.masa ?? ""] ?? row.tamilMasa}-மாஸே` : row.masa ? `${SANKALPAM_MASA[row.masa] ?? row.masa}-மாஸே` : "மாஸே";
  const year = Number(row.gregorianDate.slice(0, 4)) - (Number(row.gregorianDate.slice(5, 7)) < 4 ? 1 : 0);
  const samvatsara = SAMVATSARA_NAMES[(year - 1987 + SAMVATSARA_NAMES.length) % SAMVATSARA_NAMES.length] ?? "பராபவ";
  const ayana = solarIndex >= 3 && solarIndex <= 8 ? "தக்ஷிணாயனே" : "உத்தராயணே";
  const ritu = solarIndex >= 6 && solarIndex <= 7 ? "ஸரத்-ருதௌ" : solarIndex >= 8 && solarIndex <= 9 ? "ஹேமந்த-ருதௌ" : solarIndex >= 10 || solarIndex < 1 ? "ஶிஶிர-ருதௌ" : "வஸந்த-ருதௌ";
  const nextTithiText = nextTithi ? SANKALPAM_TITHI[nextTithi] ?? formatToken(nextTithi, true) : "";
  const nextNakshatraText = nextNakshatra ? SANKALPAM_NAKSHATRA[nextNakshatra] ?? formatToken(nextNakshatra, true) : "";
  const nextYogaText = nextYoga ? SANKALPAM_YOGA[nextYoga] ?? formatToken(nextYoga, true) : "";
  const nextKaranaText = nextKarana ? SANKALPAM_KARANA[nextKarana] ?? formatToken(nextKarana, true) : "";
  const tithiEnd = row.tithiEndLocal?.match(/T(\d{2}:\d{2})/)?.[1];
  const nakshatraEnd = row.nakshatraEndLocal?.match(/T(\d{2}:\d{2})/)?.[1];
  const yogaEnd = boundaryValue(row.boundaryAuditJSON, "yogaEndLocal");
  const karanaEnd = boundaryValue(row.boundaryAuditJSON, "karanaEndLocal");
  const now = localNowFor(row.gregorianDate);
  const isBefore = (end?: string) => !now.isDate || !end || now.minutes < Number(end.slice(0, 2)) * 60 + Number(end.slice(3, 5));
  const tithiCurrent = isBefore(tithiEnd);
  const nakshatraCurrent = isBefore(nakshatraEnd);
  const yogaCurrent = isBefore(yogaEnd);
  const karanaCurrent = isBefore(karanaEnd);
  return [{ text: "" }, { text: `${samvatsara} நாம ஸம்வத்ஸரே`, field: "Samvatsara" }, { text: " - " }, { text: ayana, field: "Ayana" }, { text: " - " }, { text: ritu, field: "Ṛtu" }, { text: " " }, { text: masa, field: "Solar Māsa" }, { text: " - " }, { text: paksha, field: "Paksha" }, { text: " -" }, { text: `${tithi}${tithiEnd ? `-(${tithiEnd})` : ""}`, field: "Tithi", active: tithiCurrent }, { text: " சுப திதெள" }, ...(nextTithiText ? [{ text: ` (அடுத்த திதி: ${nextTithiText})`, field: "Next Tithi", active: !tithiCurrent }] : []), { text: " - வாஸர: " }, { text: vara.replace("-", " "), field: "Vara" }, { text: " -" }, { text: `${nakshatra}${nakshatraEnd ? ` (${nakshatraEnd})` : ""} நக்ஷத்ர யுக்தாயாம்`, field: "Nakshatra", active: nakshatraCurrent }, ...(nextNakshatraText ? [{ text: ` (அடுத்த நக்ஷத்ரம்: ${nextNakshatraText})`, field: "Next Nakshatra", active: !nakshatraCurrent }] : []), { text: " -" }, { text: `${yoga}${yogaEnd ? `(${yogaEnd})` : ""} யோக யுக்தாயாம்`, field: "Yoga", active: yogaCurrent }, ...(nextYogaText ? [{ text: ` (அடுத்த யோகம்: ${nextYogaText})`, field: "Next Yoga", active: !yogaCurrent }] : []), { text: " - " }, { text: `${karana}${karanaEnd ? `(${karanaEnd})` : ""} கரண யுக்தாயாம்`, field: "Karaṇa", active: karanaCurrent }, ...(nextKaranaText ? [{ text: ` (அடுத்த கரணம்: ${nextKaranaText})`, field: "Next Karaṇa", active: !karanaCurrent }] : []), { text: " ஏவங்குண விசேஷண விசிஷ்டாயாம் அஸ்யாம் " }, { text: tithi, field: "Tithi", active: tithiCurrent }, { text: " சுப /புண்ய திதௌ ......." }];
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

function localPoint(value: string | undefined): { date: string; time: string } | undefined {
  const match = value?.match(/^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2})/);
  return match ? { date: match[1], time: match[2] } : undefined;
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

export function timelineBoundaryPercent(value: string | undefined, start: string | undefined, startDate: string, end: string | undefined, endDate: string): number {
  const point = localPoint(value);
  return point ? ganttPercent(point.time, point.date, start, startDate, end, endDate, 0) : 100;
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

// Kept temporarily as a comparison reference while the SVG renderer is validated.
void DayTimeline;

function ReferenceDayTimeline({ row, tamil, nextTithi, nextNakshatra, nextDaySunrise, nextDayDate }: { row: PanchangamDateRecord; tamil: boolean; nextTithi?: string; nextNakshatra?: string; nextDaySunrise?: string; nextDayDate: string }) {
  const [, setClockTick] = useState(0);
  useEffect(() => {
    const timer = globalThis.setInterval(() => setClockTick((value) => value + 1), 60_000);
    return () => globalThis.clearInterval(timer);
  }, []);
  const width = 1080;
  const left = 150;
  const right = 18;
  const plot = width - left - right;
  const axisHeight = 58;
  const rowHeight = 48;
  const rangePercent = (value: string | undefined, date = row.gregorianDate) => ganttPercent(value, date, row.sunriseLocal, row.gregorianDate, nextDaySunrise, nextDayDate, 0);
  const tithiPoint = localPoint(row.tithiEndLocal);
  const nakshatraPoint = localPoint(row.nakshatraEndLocal);
  const yogaPoint = localPoint(boundaryTimestamp(row.boundaryAuditJSON, "yogaEndLocal"));
  const karanaPoint = localPoint(boundaryTimestamp(row.boundaryAuditJSON, "karanaEndLocal"));
  const tithiEnd = tithiPoint?.time;
  const nakshatraEnd = nakshatraPoint?.time;
  const yogaEnd = yogaPoint?.time;
  const karanaEnd = karanaPoint?.time;
  const yogaNext = boundaryText(row.boundaryAuditJSON, "yogaNext");
  const karanaNext = boundaryText(row.boundaryAuditJSON, "karanaNext");
  const tithiPct = timelineBoundaryPercent(row.tithiEndLocal, row.sunriseLocal, row.gregorianDate, nextDaySunrise, nextDayDate);
  const nakshatraPct = timelineBoundaryPercent(row.nakshatraEndLocal, row.sunriseLocal, row.gregorianDate, nextDaySunrise, nextDayDate);
  const yogaPct = timelineBoundaryPercent(boundaryTimestamp(row.boundaryAuditJSON, "yogaEndLocal"), row.sunriseLocal, row.gregorianDate, nextDaySunrise, nextDayDate);
  const karanaPct = timelineBoundaryPercent(boundaryTimestamp(row.boundaryAuditJSON, "karanaEndLocal"), row.sunriseLocal, row.gregorianDate, nextDaySunrise, nextDayDate);
  const decodedWindows = [
    { id: "rahu", label: tamil ? "ராகு காலம்" : "Rahu Kalam", short: tamil ? "ராகு" : "Rahu", value: row.rahuKalamJSON, className: "rahu" },
    { id: "yama", label: tamil ? "யமகண்டம்" : "Yamagandam", short: tamil ? "யமம்" : "Yama", value: row.yamagandamJSON, className: "yamaganda" },
    { id: "gulika", label: tamil ? "குளிகை" : "Gulika Kalam", short: tamil ? "குளிகை" : "Gulika", value: row.gulikaKalamJSON, className: "gulika" },
  ].map((item) => ({ ...item, window: decodeWindow(item.value) })).filter((item) => item.window?.startLocal && item.window?.endLocal);
  const tracks = [
    { id: "tithi", label: tamil ? "திதி" : "Tithi", current: formatToken(row.tithi, tamil), next: formatToken(nextTithi, tamil), transition: tithiEnd, transitionPct: tithiPct, className: "tithi" },
    { id: "nakshatra", label: tamil ? "நட்சத்திரம்" : "Nakshatra", current: formatToken(row.nakshatra, tamil), next: formatToken(nextNakshatra, tamil), transition: nakshatraEnd, transitionPct: nakshatraPct, className: "nakshatra" },
    { id: "yoga", label: tamil ? "யோகம்" : "Yoga", current: formatToken(row.yoga, tamil), next: formatToken(yogaNext, tamil), transition: yogaEnd, transitionPct: yogaPct, className: "yoga" },
    { id: "karana", label: tamil ? "கரணம்" : "Karana", current: formatToken(row.karana, tamil), next: formatToken(karanaNext, tamil), transition: karanaEnd, transitionPct: karanaPct, className: "karana" },
  ];
  const sunsetPct = rangePercent(row.sunsetLocal, row.gregorianDate);
  const svgHeight = axisHeight + tracks.length * rowHeight + 62;
  const axis = (value: string | undefined, date: string) => left + (rangePercent(value, date) / 100) * plot;
  const now = localNowFor(row.gregorianDate);
  const sunriseMinutes = clockMinutes(row.sunriseLocal);
  const nowClock = `${String(Math.floor(now.minutes / 60)).padStart(2, "0")}:${String(now.minutes % 60).padStart(2, "0")}`;
  const nowPercent = now.isDate && sunriseMinutes !== undefined && now.minutes >= sunriseMinutes ? rangePercent(nowClock, row.gregorianDate) : undefined;
  const nowX = nowPercent === undefined ? undefined : left + (nowPercent / 100) * plot;
  return <section className="panchangam-detail-block day-timeline-block reference-timeline" aria-label={tamil ? "நாள் காலவரிசை" : "Day timeline"}>
    <div className="section-heading"><div><h3>{tamil ? "☀ நாள் காலவரிசை" : "☀ Day timeline"}</h3><p className="muted timeline-hint">{tamil ? "சூரியோதயம் → அடுத்த சூரியோதயம்" : "Sunrise → next sunrise"}</p></div><span className="status-badge">{tamil ? "மூல நேரங்கள்" : "SOURCE TIMES"}</span></div>
    <div className="reference-timeline-scroll">
      <svg className="reference-timeline-svg" viewBox={`0 0 ${width} ${svgHeight}`} role="img" aria-label={tamil ? "சூரியோதயம் முதல் அடுத்த சூரியோதயம் வரை பஞ்சாங்க காலவரிசை" : "Panchangam timeline from previous sunset to next sunrise"}>
        <rect className="timeline-day-shade" x={left} y="24" width={Math.max(0, sunsetPct / 100 * plot)} height={svgHeight - 34} />
        <rect className="timeline-night-shade" x={left + sunsetPct / 100 * plot} y="24" width={Math.max(0, plot - sunsetPct / 100 * plot)} height={svgHeight - 34} />
        {[row.sunriseLocal && { value: row.sunriseLocal, date: row.gregorianDate, label: row.sunriseLocal }, { value: "12:00", date: row.gregorianDate, label: tamil ? "நண்பகல்" : "Noon" }, row.sunsetLocal && { value: row.sunsetLocal, date: row.gregorianDate, label: row.sunsetLocal }, nextDaySunrise && { value: nextDaySunrise, date: nextDayDate, label: `+1 ${nextDaySunrise}` }].filter(Boolean).map((tick) => { const point = tick as { value: string; date: string; label: string }; const x = axis(point.value, point.date); return <g key={`${point.date}-${point.label}`}><line className="timeline-grid" x1={x} y1="31" x2={x} y2={svgHeight - 10} /><text className="timeline-tick" x={x} y="18" textAnchor={x < left + 12 ? "start" : x > left + plot - 12 ? "end" : "middle"}>{point.label}</text></g>; })}
        <text className="timeline-anchor sunrise" x={left} y="43">☀ {tamil ? "சூரியோதயம்" : "Sunrise"}</text><text className="timeline-anchor sunset" x={left + sunsetPct / 100 * plot} y="43" textAnchor="middle">☼ {tamil ? "சூரியாஸ்தமனம்" : "Sunset"} {row.sunsetLocal}</text><text className="timeline-anchor sunrise" x={left + plot} y="43" textAnchor="end">☀ {tamil ? "அடுத்த சூரியோதயம்" : "Next sunrise"}</text>
        {tracks.map((track, index) => { const y = axisHeight + index * rowHeight; const transitionX = left + ((track.transitionPct ?? 100) / 100) * plot; return <g key={track.id} className={`timeline-track timeline-track-${track.className}`}><text className="timeline-track-label" x="8" y={y + 22}>{track.label}</text><line className="timeline-track-base" x1={left} y1={y + 25} x2={left + plot} y2={y + 25} />{track.transition ? <><rect className="timeline-segment timeline-segment-current" x={left} y={y + 6} width={Math.max(1, transitionX - left)} height="25" rx="6" /><rect className="timeline-segment timeline-segment-next" x={transitionX} y={y + 6} width={Math.max(1, left + plot - transitionX)} height="25" rx="6" /><text className="timeline-segment-label" x={left + Math.max(1, transitionX - left) / 2} y={y + 22} textAnchor="middle">{track.current}</text><text className="timeline-segment-label" x={transitionX + Math.max(1, left + plot - transitionX) / 2} y={y + 22} textAnchor="middle">{track.next}</text><line className="timeline-transition" x1={transitionX} y1={y + 4} x2={transitionX} y2={y + 36} /><g className="timeline-transition-pill"><rect x={Math.max(left, Math.min(left + plot - 48, transitionX - 24))} y={y + 35} width="48" height="14" rx="7" /><text x={Math.max(left, Math.min(left + plot - 48, transitionX - 24)) + 24} y={y + 45} textAnchor="middle">{track.transition}</text></g></> : <><rect className="timeline-segment timeline-segment-single" x={left} y={y + 6} width={plot} height="25" rx="6" /><text className="timeline-segment-label" x={left + plot / 2} y={y + 22} textAnchor="middle">{track.current}</text></>}</g>; })}
        <g className="timeline-window-track"><text className="timeline-track-label" x="8" y={axisHeight + tracks.length * rowHeight + 22}>{tamil ? "தவிர்க்கவும்" : "Avoid"}</text><line className="timeline-track-base" x1={left} y1={axisHeight + tracks.length * rowHeight + 25} x2={left + plot} y2={axisHeight + tracks.length * rowHeight + 25} />{decodedWindows.map((item) => { const start = item.window?.startLocal; const end = item.window?.endLocal; const x1 = axis(start, row.gregorianDate); const x2 = axis(end, row.gregorianDate); return <g key={item.id} className={`timeline-window ${item.className}`}><rect x={x1} y={axisHeight + tracks.length * rowHeight + 9} width={Math.max(2, x2 - x1)} height="20" rx="7" /><text className="timeline-window-label" x={(x1 + x2) / 2} y={axisHeight + tracks.length * rowHeight + 23} textAnchor="middle">{item.short}</text><text className="timeline-window-time" x={(x1 + x2) / 2} y={axisHeight + tracks.length * rowHeight + 44} textAnchor="middle">{start}–{end}</text></g>; })}</g>
        {nowX !== undefined && <g className="timeline-now" aria-label={tamil ? `இப்போது ${nowClock}` : `Now ${nowClock}`}><rect className="timeline-now-slice" x={nowX - 7} y="24" width="14" height={svgHeight - 34} rx="7" /><line x1={nowX} y1="24" x2={nowX} y2={svgHeight - 10} /><text x={nowX} y={svgHeight - 2} textAnchor="middle">{tamil ? `இப்போது ${nowClock}` : `Now ${nowClock}`}</text></g>}
      </svg>
    </div>
    <div className="reference-timeline-mobile">{tracks.map((track) => <div className="timeline-mobile-row" key={track.id}><strong>{track.label} ·</strong><div className={`timeline-mobile-rail timeline-mobile-${track.className}`}><span style={{ flex: track.transitionPct ? track.transitionPct : 100 }}>{track.current}</span>{track.next && <span style={{ flex: track.transitionPct ? 100 - track.transitionPct : 0 }}>{track.next}</span>}</div></div>)}<div className="timeline-mobile-windows">{decodedWindows.map((item) => <span key={item.id}><strong>{item.short}</strong><small>{item.window?.startLocal}–{item.window?.endLocal}</small></span>)}</div></div>
    <p className="timeline-subheading">{tamil ? "இன்றைய மாற்றங்கள்" : "Today’s changes"}</p>
  </section>;
}

export function PanchangamOverview({ dates }: { dates: PanchangamDateRecord[] }) {
  const ordered = useMemo(() => [...dates].sort((left, right) => left.gregorianDate.localeCompare(right.gregorianDate)), [dates]);
  const [selectedDate, setSelectedDate] = useState(todayInThanjavur);
  const activeDate = ordered.some((date) => date.gregorianDate === selectedDate) ? selectedDate : ordered[0]?.gregorianDate ?? "";
  const selectedIndex = Math.max(0, ordered.findIndex((date) => date.gregorianDate === activeDate));
  const row = ordered[selectedIndex];
  const [language, setLanguage] = useState<PanchangamLanguage>("ta");
  const [viewMode, setViewMode] = useState<PanchangamViewMode>("mechanical");
  const [sankalpamCopied, setSankalpamCopied] = useState(false);
  const tamil = language === "ta";
  const previousTithi = adjacentValue(row?.tithi, TITHI_SEQUENCE, -1);
  const nextTithi = adjacentValue(row?.tithi, TITHI_SEQUENCE, 1);
  const previousNakshatra = adjacentValue(row?.nakshatra, NAKSHATRA_SEQUENCE, -1);
  const nextNakshatra = adjacentValue(row?.nakshatra, NAKSHATRA_SEQUENCE, 1);
  const nextYoga = boundaryText(row?.boundaryAuditJSON, "yogaNext") ?? ordered[selectedIndex + 1]?.yoga;
  const nextKarana = boundaryText(row?.boundaryAuditJSON, "karanaNext") ?? ordered[selectedIndex + 1]?.karana;
  const sankalpamParts = row ? sankalpamPreview(row, nextTithi, nextNakshatra, nextYoga, nextKarana) : [];
  const yearName = sankalpamParts.find((part) => part.field === "Samvatsara")?.text.split(" நாம")[0] ?? "—";
  const ayanaName = sankalpamParts.find((part) => part.field === "Ayana")?.text ?? "—";
  const rituName = sankalpamParts.find((part) => part.field === "Ṛtu")?.text ?? "—";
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
      <div className="panchangam-view-tabs" role="tablist" aria-label={tamil ? "பஞ்சாங்க காட்சி" : "Pañcāṅgam view"}><button type="button" role="tab" aria-selected={viewMode === "mechanical"} className={viewMode === "mechanical" ? "active" : ""} onClick={() => setViewMode("mechanical")}>{tamil ? "இயந்திரம்" : "Mechanical"}</button><button type="button" role="tab" aria-selected={viewMode === "cakra"} className={viewMode === "cakra" ? "active" : ""} onClick={() => setViewMode("cakra")}>{tamil ? "கால சக்கரம்" : "Kāla Cakra"}</button><button type="button" role="tab" aria-selected={viewMode === "read"} className={viewMode === "read" ? "active" : ""} onClick={() => setViewMode("read")}>{tamil ? "வாசிப்பு" : "Read"}</button></div>
      {viewMode === "mechanical" && <MechanicalPanchangam row={row} nextTithi={nextTithi} nextNakshatra={nextNakshatra} formatToken={(value) => formatToken(value, tamil)} tamil={tamil} yearName={yearName} ayana={ayanaName} rituName={rituName} onRead={() => setViewMode("read")} />}
      {viewMode === "cakra" && <KalaCakra row={row} nextTithi={nextTithi} formatToken={(value) => formatToken(value, tamil)} tamil={tamil} yearName={yearName} ayana={ayanaName} rituName={rituName} />}
      {viewMode === "read" && <RecitationMode parts={sankalpamParts} tamil={tamil} onBack={() => setViewMode("mechanical")} />}
      {viewMode !== "read" && <div className="panchangam-reading-content">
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
      <ReferenceDayTimeline row={row} nextTithi={nextTithi} nextNakshatra={nextNakshatra} nextDaySunrise={ordered[selectedIndex + 1]?.sunriseLocal} nextDayDate={ordered[selectedIndex + 1]?.gregorianDate ?? row.gregorianDate} tamil={tamil} />
      <div className="panchangam-detail-block sankalpam-block"><div className="section-heading"><h3>{tamil ? "சங்கல்பம் · Sankalpam" : "Sankalpam context"}</h3><span className="status-badge">{tamil ? "மூலத் தகவல்" : "SOURCE CONTEXT"}</span></div><p className="muted">{tamil ? "சங்கல்பம் தயாரிக்க இந்த பஞ்சாங்கச் சூழலைப் பயன்படுத்தவும். முழு சடங்கு உரை நோக்கம் / பிரயோகத்தைப் பொறுத்தது." : "Use this Panchanga context when preparing a ceremony-specific Sankalpam. Exact ritual wording remains purpose/prayoga-specific."}</p><div className="sankalpam-fields"><span><small>{tamil ? "சந்திர மாதம் / Lunar Māsa" : "Lunar Māsa"}</small><strong>{row.masa || (tamil ? "மூலத்தில் இல்லை" : "Not supplied by source")}</strong></span><span><small>{tamil ? "சூரிய மாதம் / Solar Māsa" : "Solar Māsa"}</small><strong>{row.solarMasa || "—"}</strong></span><span><small>{tamil ? "தமிழ் மாதம் / Tamil Māsa" : "Tamil Māsa"}</small><strong>{row.tamilMasa || "—"}</strong></span><span><small>{tamil ? "பக்ஷம் / Paksha" : "Paksha"}</small><strong>{row.paksha || "—"}</strong></span><span><small>{tamil ? "வாரம் / Vara" : "Vara"}</small><strong>{formatWeekday(row.vara, tamil)}</strong></span><span><small>{tamil ? "திதி / Tithi" : "Tithi"}</small><strong>{formatToken(row.tithi, tamil)}</strong></span><span><small>{tamil ? "நட்சத்திரம் / Nakshatra" : "Nakshatra"}</small><strong>{formatToken(row.nakshatra, tamil)}</strong></span><span><small>{tamil ? "யோகம் / Yoga" : "Yoga"}</small><strong>{formatToken(row.yoga, tamil)}</strong></span><span><small>{tamil ? "கரணம் / Karaṇa" : "Karana"}</small><strong>{formatToken(row.karana, tamil)}</strong></span><span><small>{tamil ? "இடம் / Place · timezone" : "Place · timezone"}</small><strong>Thanjavur · {row.timezone}</strong></span></div></div>
      <div className="sankalpam-preview"><div className="section-heading"><h3>{formatDate(row.gregorianDate).replace(/-/g, " -")} {tamil ? "ஸங்கல்பம்" : "Sankalpam"}</h3><div className="sankalpam-actions"><span className="status-badge">{tamil ? "தின விவரங்கள் · சரிபார்க்கவும்" : "DAY DETAILS · REVIEW"}</span>{tamil && <button type="button" className="secondary sankalpam-copy" onClick={() => { const clipboard = globalThis.navigator?.clipboard; if (clipboard) void clipboard.writeText(sankalpamPreview(row, nextTithi, nextNakshatra, nextYoga, nextKarana).map((part) => part.text).join("")).then(() => setSankalpamCopied(true)); }} aria-label="Copy Sankalpam recitation">{sankalpamCopied ? "Copied" : "▣ Copy recitation"}</button>}</div></div><p className="sankalpam-recitation">{tamil ? sankalpamPreview(row, nextTithi, nextNakshatra, nextYoga, nextKarana).map((part, index) => part.field ? <mark className={`sankalpam-variable${part.active ? " active" : ""}`} title={part.active ? `${part.field} · current now` : part.field} key={`${part.field}-${index}`}><small>{part.field}</small>{part.text}</mark> : <span key={`sankalpam-${index}`}>{part.text}</span>) : "Switch to Tamil to view the source-backed day details."}</p><p className="sankalpam-legend">{tamil ? "நிறமிட்ட பகுதிகள்: பஞ்சாங்க மாறிகள் · கரும் நிறம்: தற்போதைய நேர நிலை" : "Highlighted text represents day-specific Panchangam variables; stronger color marks the current time state."}</p></div>
      <div className="shraddha-tithi-card"><div><small>{tamil ? "ச்ரார்த்த.தி / Shraddha Tithi" : "Shraddha Tithi"}</small><strong>{formatToken(row.tithi, tamil)}</strong></div><div><small>{tamil ? "சூரியோதய நாள் குறிப்பு" : "Sunrise-day reference"}</small><span>{row.tithiEndLocal?.match(/T(\d{2}:\d{2})/)?.[1] ? `${tamil ? "முடிவு" : "Ends"} · ${row.tithiEndLocal.match(/T(\d{2}:\d{2})/)?.[1]}` : tamil ? "முடிவு நேரம் இல்லை" : "End time unavailable"}</span></div><div><small>{tamil ? "அடுத்த திதி" : "Next Tithi"}</small><span>{formatToken(nextTithi, tamil)}</span></div><p>{tamil ? "இது சூரியோதய பஞ்சாங்கத் திதி குறிப்பு. ச்ரார்த்த அனுஷ்டானத் தகுதி குடும்ப / சம்பிரதாய விதியின்படி தனியாகச் சரிபார்க்க வேண்டும்." : "Sunrise Panchangam reference only. Shraddha observance eligibility must be checked against the family/tradition rule profile."}</p></div>
      <div className="panchangam-windows"><WindowLine label="Rahu Kalam" value={row.rahuKalamJSON} /><WindowLine label="Yamagandam" value={row.yamagandamJSON} /><WindowLine label="Gulika Kalam" value={row.gulikaKalamJSON} /></div>
      <p className="muted">Source: {row.sourceLabel ?? "Vakya Panchangam"} · {row.sourceVersion}{row.sourceRevision ? ` · revision ${row.sourceRevision}` : ""}{row.verified ? " · verified" : " · awaiting review"}</p>
      <div className="panchangam-timeline" aria-label="Panchangam timeline"><div className="timeline-heading"><small>{tamil ? "அருகிலுள்ள தேதிகள் / Nearby dates" : "Nearby dates"}</small><span>{selectedIndex + 1} of {ordered.length}</span></div>{timeline.map((date) => <button type="button" key={date.id} className={date.gregorianDate === row.gregorianDate ? "timeline-day active" : "timeline-day"} onClick={() => setSelectedDate(date.gregorianDate)}><strong>{formatDate(date.gregorianDate)}</strong><span>{formatToken(date.tithi, tamil) || "Tithi pending"}</span><span>{formatToken(date.nakshatra, tamil) || "Nakshatra pending"}</span></button>)}</div>
      </div>}
    </>}
  </section>;
}
