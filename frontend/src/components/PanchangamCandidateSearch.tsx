import { useState, type FormEvent } from "react";
import { DEFAULT_PANCHANGAM_PROFILE } from "../domain/panchangamProfile";
import { findPanchangamCandidates, type PanchangamCandidateRequest, type PanchangamCandidateResult } from "../api/panchangamCandidates";

type Requester = (apiOrigin: string, request: PanchangamCandidateRequest) => Promise<PanchangamCandidateResult>;

export function PanchangamCandidateSearch({ apiOrigin = import.meta.env.VITE_API_ORIGIN || "", requester = findPanchangamCandidates }: { apiOrigin?: string; requester?: Requester }) {
  const [ritualType, setRitualType] = useState("AMAVASYA_TARPANAM");
  const [requestedStart, setRequestedStart] = useState("");
  const [requestedEnd, setRequestedEnd] = useState("");
  const [requiredTithi, setRequiredTithi] = useState("AMAVASYA");
  const [requiredNakshatra, setRequiredNakshatra] = useState("");
  const [familyTradition, setFamilyTradition] = useState("TAMIL");
  const [eventTypeId, setEventTypeId] = useState("");
  const [result, setResult] = useState<PanchangamCandidateResult>();
  const [message, setMessage] = useState("");

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!apiOrigin) { setMessage("Candidate search requires the authenticated API."); return; }
    if (!requestedStart || !requestedEnd) { setMessage("A requested start and end date are required."); return; }
    try {
      const request: PanchangamCandidateRequest = { ritualType, requestedStart, requestedEnd, panchangamProfileId: DEFAULT_PANCHANGAM_PROFILE.id, ...(eventTypeId ? { eventTypeId } : {}), ...(requiredTithi ? { requiredTithi } : {}), ...(requiredNakshatra ? { requiredNakshatra } : {}), familyTradition };
      setResult(await requester(apiOrigin, request));
      setMessage("");
    } catch { setMessage("Candidate search could not be completed; no authoritative event was created."); }
  }

  return <section className="panel"><h2>Panchangam candidate dates</h2><p className="muted">Suggestions use verified curated rows for {DEFAULT_PANCHANGAM_PROFILE.name}. They never create a ceremony automatically.</p><form onSubmit={(event) => void submit(event)}><label>Ritual type<input aria-label="Candidate ritual type" value={ritualType} onChange={(event) => setRitualType(event.target.value)} /></label><label>Event type ID (optional)<input aria-label="Candidate event type ID" value={eventTypeId} onChange={(event) => setEventTypeId(event.target.value)} placeholder="Use managed EventTypeID to apply its Panchangam rules" /></label><label>Requested start<input aria-label="Candidate requested start" type="date" value={requestedStart} onChange={(event) => setRequestedStart(event.target.value)} /></label><label>Requested end<input aria-label="Candidate requested end" type="date" value={requestedEnd} onChange={(event) => setRequestedEnd(event.target.value)} /></label><label>Required Tithi<input aria-label="Candidate required Tithi" value={requiredTithi} onChange={(event) => setRequiredTithi(event.target.value)} placeholder="Optional" /></label><label>Required Nakshatra<input aria-label="Candidate required Nakshatra" value={requiredNakshatra} onChange={(event) => setRequiredNakshatra(event.target.value)} placeholder="Optional" /></label><label>Family tradition<select aria-label="Candidate family tradition" value={familyTradition} onChange={(event) => setFamilyTradition(event.target.value)}><option>TAMIL</option><option>KANNADA</option><option>TELUGU</option><option>MALAYALAM</option></select></label><button type="submit">Find candidate dates</button></form>{message && <p className={message.includes("could not") || message.includes("required") || message.includes("requires") ? "reason" : "muted"}>{message}</p>}{result?.candidates.map((candidate) => <article className="attention" key={candidate.observanceDate}><strong>{candidate.observanceDate} · {candidate.status}</strong><span>{candidate.timeWindowStartLocal ?? "Time pending"}–{candidate.timeWindowEndLocal ?? "Time pending"} · {candidate.explanation}</span><span>Source: {candidate.sourceLabel} {candidate.sourceVersion} · {candidate.sourceRevision}</span><span>Explicit acceptance required before scheduling.</span></article>)}{result && !result.candidates.length && <p className="reason">{result.unresolvedExplanation}</p>}</section>;
}
