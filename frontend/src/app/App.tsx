import { BrowserRouter, Link, NavLink, Route, Routes } from "react-router-dom";
import { useEffect, useRef, useState } from "react";
import { resolveSession, type SessionState } from "../auth/session";
import { VadhiyarDatabase, seedLocalFixtures, type ClientRecord, type SyncState } from "../db/database";
import type { EventSummary, Role } from "../domain/enums";
import { flushOutboxInBackground, reconcileInBackground } from "../sync/background";
import { readOutboxSnapshot, retryMutation, type OutboxSnapshot } from "../sync/outbox";
import "./styles.css";

function EventRow({ event }: { event: EventSummary }) {
  return <article className="event-row" data-testid="compact-event-row">
    <div className="event-copy"><strong>{event.time} · {event.title}</strong><div className="muted">{event.client} · {event.location}</div>{event.reason && <div className="reason">Why: {event.reason}</div>}
      <div className="row-actions"><button type="button">View</button><button type="button" className="secondary">Map</button><button type="button" className="secondary">WhatsApp</button></div>
    </div><span className={`badge ${event.readinessStatus.toLowerCase()}`}>{event.readinessStatus}</span>
  </article>;
}

function FieldMode({ title, events }: { title: string; events: EventSummary[] }) {
  return <main><p className="eyebrow">Compact Field Mode · cached</p><h1>{title}</h1><p className="muted">Rendered from IndexedDB before any background synchronization.</p><section className="panel"><h2>{events.length} ceremonies</h2>{events.length ? events.map((event) => <EventRow key={event.id} event={event} />) : <p className="muted">No ceremonies in this cached window.</p>}</section></main>;
}

function Home({ role, events }: { role: Role; events: EventSummary[] }) {
  const attention = events.filter((event) => event.readinessStatus !== "READY");
  return <main><p className="eyebrow">{role === "ADMIN" ? "Lead workspace" : "Assigned work"}</p><h1>{role === "ADMIN" ? "Command Center" : "My Assigned Ceremonies"}</h1><p className="muted">Local fixture data is rendered from IndexedDB before any network reconciliation.</p>
    {role === "ADMIN" && <section className="panel"><h2>Needs attention</h2>{attention.length ? attention.map((event) => <div className="attention" key={event.id}><strong>{event.title}</strong><span>{event.reason ?? "Review required."}</span></div>) : <p className="muted">Nothing needs attention.</p>}</section>}
    <section className="panel"><h2>{role === "ADMIN" ? "Next up" : "My assigned ceremonies"}</h2>{events.map((event) => <EventRow key={event.id} event={event} />)}</section>
    {role === "ADMIN" && <section className="split-focus"><section className="panel"><h2>Admin insights</h2><p className="muted">Confirmations, readiness, and operational review are visible from cached state.</p></section><section className="panel"><h2>Review queue</h2><p className="muted">Tasks and intake items appear here as they synchronize.</p></section></section>}
  </main>;
}

function Clients({ clients }: { clients: ClientRecord[] }) {
  return <main><p className="eyebrow">Authorized cache</p><h1>Clients</h1><p className="muted">Only clients included in the current authorized dataset are shown.</p><section className="panel">{clients.map((client) => <article className="client-row" key={client.id}><strong>{client.displayName}</strong><span>{client.locality ?? "Locality pending"}</span><Link to={`/clients/${client.id}`}>View</Link></article>)}</section></main>;
}

function More({ sync, outbox, onRetry }: { sync?: SyncState; outbox: OutboxSnapshot; onRetry: (requestId: string) => void }) {
  return <main><p className="eyebrow">System status</p><h1>More</h1><section className="panel"><h2>Last sync</h2><p className="muted">{sync?.lastSyncAt ? new Date(sync.lastSyncAt).toLocaleString() : "Not synchronized yet"}</p><p className="muted">Dataset: {sync?.datasetGeneration ?? "local fixture"}</p></section><section className="panel"><h2>Offline changes</h2>{outbox.pending ? <p className="muted">{outbox.pending} change{outbox.pending === 1 ? "" : "s"} waiting to sync{outbox.scheduledRetry ? ` · ${outbox.scheduledRetry} scheduled for retry` : ""}.</p> : <p className="muted">No pending offline changes.</p>}{outbox.needsReview > 0 && <><p className="reason">{outbox.needsReview} change{outbox.needsReview === 1 ? "" : "s"} need review before retry.</p>{outbox.needsReviewIds.map((requestId) => <button key={requestId} type="button" onClick={() => onRetry(requestId)}>Retry reviewed change</button>)}</>}</section></main>;
}

function SessionBoundary({ session }: { session: Exclude<SessionState, { status: "FIXTURE" }> }) {
  if (session.status === "LOADING") return <main><p className="eyebrow">Secure session</p><h1>Checking session</h1><p className="muted">Verifying access before loading authorized data.</p></main>;
  if (session.status === "AUTH_REQUIRED") return <main><p className="eyebrow">Secure session</p><h1>Sign-in required</h1><p className="muted">No valid application session was found. Sign in with the configured Google Identity flow to continue.</p></main>;
  if (session.status === "ERROR") return <main><p className="eyebrow">Secure session</p><h1>Session unavailable</h1><p className="muted">The application could not verify the current session. Try again when the API is available.</p></main>;
  return <main><p className="eyebrow">Authorized session</p><h1>Preparing your workspace</h1><p className="muted">Signed in as {session.user.displayName}. Authorized cache bootstrap will load before operational data is shown.</p></main>;
}

export default function App() {
  const [role, setRole] = useState<Role>("ADMIN");
  const fixtureMode = !import.meta.env.VITE_API_ORIGIN;
  const [session, setSession] = useState<SessionState>(fixtureMode ? { status: "FIXTURE" } : { status: "LOADING" });
  const [events, setEvents] = useState<EventSummary[]>([]);
  const [clients, setClients] = useState<ClientRecord[]>([]);
  const [sync, setSync] = useState<SyncState>();
  const [outbox, setOutbox] = useState<OutboxSnapshot>({ pending: 0, needsReview: 0, scheduledRetry: 0, needsReviewIds: [] });
  const dbRef = useRef<VadhiyarDatabase | undefined>(undefined);
  useEffect(() => { if (fixtureMode) return; let cancelled = false; void resolveSession().then((next) => { if (!cancelled) setSession(next); }); return () => { cancelled = true; }; }, [fixtureMode]);
  useEffect(() => {
    if (session.status !== "FIXTURE") return;
    const db = new VadhiyarDatabase({ environment: "local", googleSubject: "fixture-user", datasetGeneration: "fixture" }); dbRef.current = db; let cancelled = false;
    const refresh = async () => { const [nextEvents, nextClients, nextSync, nextOutbox] = await Promise.all([db.events.toArray(), db.clients.toArray(), db.syncState.get("current"), readOutboxSnapshot(db)]); if (!cancelled) { setEvents(nextEvents); setClients(nextClients); setSync(nextSync); setOutbox(nextOutbox); } };
    void seedLocalFixtures(db, role).then(refresh).then(async () => { await reconcileInBackground(db); await flushOutboxInBackground(db); await refresh(); }).catch((error: unknown) => { if (!cancelled) console.error(error); });
    return () => { cancelled = true; if (dbRef.current === db) dbRef.current = undefined; db.close(); };
  }, [role, session.status]);
  if (session.status !== "FIXTURE") return <div className="app"><SessionBoundary session={session} /></div>;
  const retryReview = async (requestId: string) => { const db = dbRef.current; if (!db) return; await retryMutation(db, requestId); setOutbox(await readOutboxSnapshot(db)); };
  return <BrowserRouter><div className="app"><header><span className="brand">Vadhiyar Calendar</span><label>Role <select aria-label="Role" value={role} onChange={(e) => setRole(e.target.value as Role)}><option>ADMIN</option><option>ASSISTANT</option></select></label></header><Routes><Route path="/" element={<Home role={role} events={events} />} /><Route path="/today" element={<FieldMode title="Today" events={events.slice(0, 1)} />} /><Route path="/week" element={<FieldMode title="This Week" events={events} />} /><Route path="/clients" element={<Clients clients={clients} />} /><Route path="/clients/:clientId" element={<main><p className="eyebrow">Client detail</p><h1>Client detail</h1><p className="muted">Details load from the authorized local cache in the next domain slice.</p></main>} /><Route path="/more" element={<More sync={sync} outbox={outbox} onRetry={retryReview} />} /></Routes><nav>{[["/", "Home"], ["/today", "Today"], ["/week", "This Week"], ["/clients", "Clients"], ["/more", "More"]].map(([path, label]) => <NavLink key={path} to={path} end={path === "/"}>{label}</NavLink>)}</nav></div></BrowserRouter>;
}
