import { BrowserRouter, NavLink, Route, Routes } from "react-router-dom";
import { useEffect, useState } from "react";
import { VadhiyarDatabase, seedLocalFixtures } from "../db/database";
import type { EventSummary, Role } from "../domain/enums";
import "./styles.css";

function Home({ role, events }: { role: Role; events: EventSummary[] }) {
  return <main><p className="eyebrow">{role === "ADMIN" ? "Lead workspace" : "Assigned work"}</p><h1>{role === "ADMIN" ? "Command Center" : "My Assigned Ceremonies"}</h1><p className="muted">Local fixture data is rendered from IndexedDB before any network reconciliation.</p><section className="panel"><h2>{role === "ADMIN" ? "Next up" : "Today"}</h2>{events.map((event) => <EventRow key={event.id} event={event} />)}</section></main>;
}

function EventRow({ event }: { event: EventSummary }) { return <article className="event-row"><div><strong>{event.time} · {event.title}</strong><div className="muted">{event.client} · {event.location}</div>{event.reason && <div className="reason">Why: {event.reason}</div>}</div><span className={`badge ${event.readinessStatus.toLowerCase()}`}>{event.readinessStatus}</span></article>; }
function Placeholder({ title }: { title: string }) { return <main><p className="eyebrow">Foundation route</p><h1>{title}</h1><p className="muted">This route is intentionally a foundation placeholder for the next phase.</p></main>; }

export default function App() {
  const [role, setRole] = useState<Role>("ADMIN"); const [events, setEvents] = useState<EventSummary[]>([]);
  useEffect(() => { const db = new VadhiyarDatabase({ environment: "local", googleSubject: "fixture-user", datasetGeneration: "fixture" }); let cancelled = false; void seedLocalFixtures(db, role).then(() => db.events.toArray()).then((records) => { if (!cancelled) setEvents(records); }).catch((error: unknown) => { if (!cancelled) console.error(error); }); return () => { cancelled = true; }; }, [role]);
  return <BrowserRouter><div className="app"><header><span className="brand">Vadhiyar Calendar</span><label>Role <select value={role} onChange={(e) => setRole(e.target.value as Role)}><option>ADMIN</option><option>ASSISTANT</option></select></label></header><Routes><Route path="/" element={<Home role={role} events={events} />} /><Route path="/today" element={<><Placeholder title="Today" /><section className="panel"><h2>Cached ceremonies</h2>{events.map((event) => <EventRow key={event.id} event={event} />)}</section></>} /><Route path="/week" element={<Placeholder title="This Week" />} /><Route path="/clients" element={<Placeholder title="Clients" />} /><Route path="/more" element={<Placeholder title="More" />} /></Routes><nav>{[["/", "Home"], ["/today", "Today"], ["/week", "This Week"], ["/clients", "Clients"], ["/more", "More"]].map(([path, label]) => <NavLink key={path} to={path} end={path === "/"}>{label}</NavLink>)}</nav></div></BrowserRouter>;
}
