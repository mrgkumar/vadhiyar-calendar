import { BrowserRouter, Link, NavLink, Route, Routes } from "react-router-dom";
import { useEffect, useState } from "react";
import { VadhiyarDatabase, seedLocalFixtures, type ClientRecord, type SyncState } from "../db/database";
import type { EventSummary, Role } from "../domain/enums";
import { reconcileInBackground } from "../sync/background";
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

function More({ sync }: { sync?: SyncState }) {
  return <main><p className="eyebrow">System status</p><h1>More</h1><section className="panel"><h2>Last sync</h2><p className="muted">{sync?.lastSyncAt ? new Date(sync.lastSyncAt).toLocaleString() : "Not synchronized yet"}</p><p className="muted">Dataset: {sync?.datasetGeneration ?? "local fixture"}</p></section></main>;
}

export default function App() {
  const [role, setRole] = useState<Role>("ADMIN");
  const [events, setEvents] = useState<EventSummary[]>([]);
  const [clients, setClients] = useState<ClientRecord[]>([]);
  const [sync, setSync] = useState<SyncState>();
  useEffect(() => {
    const db = new VadhiyarDatabase({ environment: "local", googleSubject: "fixture-user", datasetGeneration: "fixture" }); let cancelled = false;
    void seedLocalFixtures(db, role).then(async () => ({ events: await db.events.toArray(), clients: await db.clients.toArray(), sync: await db.syncState.get("current") })).then(async (data) => { if (!cancelled) { setEvents(data.events); setClients(data.clients); setSync(data.sync); } await reconcileInBackground(db); return { events: await db.events.toArray(), clients: await db.clients.toArray(), sync: await db.syncState.get("current") }; }).then((data) => { if (!cancelled) { setEvents(data.events); setClients(data.clients); setSync(data.sync); } }).catch((error: unknown) => { if (!cancelled) console.error(error); });
    return () => { cancelled = true; db.close(); };
  }, [role]);
  return <BrowserRouter><div className="app"><header><span className="brand">Vadhiyar Calendar</span><label>Role <select aria-label="Role" value={role} onChange={(e) => setRole(e.target.value as Role)}><option>ADMIN</option><option>ASSISTANT</option></select></label></header><Routes><Route path="/" element={<Home role={role} events={events} />} /><Route path="/today" element={<FieldMode title="Today" events={events.slice(0, 1)} />} /><Route path="/week" element={<FieldMode title="This Week" events={events} />} /><Route path="/clients" element={<Clients clients={clients} />} /><Route path="/clients/:clientId" element={<main><p className="eyebrow">Client detail</p><h1>Client detail</h1><p className="muted">Details load from the authorized local cache in the next domain slice.</p></main>} /><Route path="/more" element={<More sync={sync} />} /></Routes><nav>{[["/", "Home"], ["/today", "Today"], ["/week", "This Week"], ["/clients", "Clients"], ["/more", "More"]].map(([path, label]) => <NavLink key={path} to={path} end={path === "/"}>{label}</NavLink>)}</nav></div></BrowserRouter>;
}
