import { BrowserRouter, Link, NavLink, Route, Routes, useParams } from "react-router-dom";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { resolveSession, type SessionState } from "../auth/session";
import { recordOutreachLaunch } from "../api/outreach";
import { VadhiyarDatabase, seedLocalFixtures, type AssignmentRecord, type ClientContactRecord, type ClientRecord, type ConflictRecord, type IntakeRequestRecord, type SyncState, type TaskRecord } from "../db/database";
import type { AssignmentStatus, EventSummary, OperationalConflictStatus, OutreachChannel, Role, TaskStatus } from "../domain/enums";
import { flushOutboxInBackground, reconcileInBackground } from "../sync/background";
import { enqueueMutation, readOutboxSnapshot, retryMutation, type OutboxSnapshot } from "../sync/outbox";
import { bootstrapAuthenticatedCache } from "../sync/bootstrap";
import "./styles.css";

function EventRow({ event }: { event: EventSummary }) {
  return <article className="event-row" data-testid="compact-event-row">
    <div className="event-copy"><strong>{event.time} · {event.title}</strong><div className="muted">{event.client} · {event.location}</div>{event.reason && <div className="reason">Why: {event.reason}</div>}
      <div className="row-actions"><Link className="button-link" to={`/events/${event.id}`}>View</Link><button type="button" className="secondary">Map</button><button type="button" className="secondary">WhatsApp</button></div>
    </div><span className={`badge ${event.readinessStatus.toLowerCase()}`}>{event.readinessStatus}</span>
  </article>;
}

function FieldMode({ title, events }: { title: string; events: EventSummary[] }) {
  return <main><p className="eyebrow">Compact Field Mode · cached</p><h1>{title}</h1><p className="muted">Rendered from IndexedDB before any background synchronization.</p><section className="panel"><h2>{events.length} ceremonies</h2>{events.length ? events.map((event) => <EventRow key={event.id} event={event} />) : <p className="muted">No ceremonies in this cached window.</p>}</section></main>;
}

function Home({ role, events, tasks }: { role: Role; events: EventSummary[]; tasks: TaskRecord[] }) {
  const attention = events.filter((event) => event.readinessStatus !== "READY");
  return <main><p className="eyebrow">{role === "ADMIN" ? "Lead workspace" : "Assigned work"}</p><h1>{role === "ADMIN" ? "Command Center" : "My Assigned Ceremonies"}</h1><p className="muted">Local fixture data is rendered from IndexedDB before any network reconciliation.</p>
    {role === "ADMIN" && <section className="panel"><h2>Needs attention</h2>{attention.length || tasks.length ? <>{attention.map((event) => <div className="attention" key={event.id}><strong>{event.title}</strong><span>{event.reason ?? "Review required."}</span></div>)}{tasks.map((task) => <div className="attention" key={task.id}><strong>{task.title}</strong><span>{task.status}{task.waitingOn ? ` · Waiting for ${task.waitingOn}` : " · Review required."}</span></div>)}</> : <p className="muted">Nothing needs attention.</p>}</section>}
    <section className="panel"><h2>{role === "ADMIN" ? "Next up" : "My assigned ceremonies"}</h2>{events.map((event) => <EventRow key={event.id} event={event} />)}</section>
    {role === "ADMIN" && <section className="split-focus"><section className="panel"><h2>Admin insights</h2><p className="muted">Confirmations, readiness, and operational review are visible from cached state.</p></section><section className="panel"><h2>Review queue</h2><p className="muted">Tasks and intake items appear here as they synchronize.</p></section></section>}
  </main>;
}

function Clients({ clients }: { clients: ClientRecord[] }) {
  return <main><p className="eyebrow">Authorized cache</p><h1>Clients</h1><p className="muted">Only clients included in the current authorized dataset are shown.</p><section className="panel">{clients.map((client) => <article className="client-row" key={client.id}><strong>{client.displayName}</strong><span>{client.locality ?? "Locality pending"}</span><Link to={`/clients/${client.id}`}>View</Link></article>)}</section></main>;
}

function ClientEditForm({ client, onSave }: { client: ClientRecord; onSave: (clientId: string, version: number, patch: { displayName: string; locality?: string }) => Promise<void> }) {
  const [displayName, setDisplayName] = useState(client.displayName);
  const [locality, setLocality] = useState(client.locality ?? "");
  const [saveState, setSaveState] = useState<"IDLE" | "SAVED" | "ERROR">("IDLE");
  const save = async (event: FormEvent) => { event.preventDefault(); if (!displayName.trim()) return; try { await onSave(client.id, client.version, { displayName: displayName.trim(), locality: locality.trim() || undefined }); setSaveState("SAVED"); } catch { setSaveState("ERROR"); } };
  return <form className="panel" onSubmit={save}><h2>Edit client</h2><label>Display name<input aria-label="Display name" value={displayName} onChange={(event) => setDisplayName(event.target.value)} /></label><label>Locality<input aria-label="Locality" value={locality} onChange={(event) => setLocality(event.target.value)} /></label><button type="submit">Save client changes</button>{saveState === "SAVED" && <p className="muted">Saved locally and queued for server synchronization.</p>}{saveState === "ERROR" && <p className="reason">Change could not be queued. No authoritative data was changed.</p>}</form>;
}

function ClientDetailView({ clientId, clients, contacts, canEdit, onSave }: { clientId: string; clients: ClientRecord[]; contacts: ClientContactRecord[]; canEdit: boolean; onSave: (clientId: string, version: number, patch: { displayName: string; locality?: string }) => Promise<void> }) {
  const client = clients.find((item) => item.id === clientId);
  if (!client) return <main><p className="eyebrow">Authorized cache</p><h1>Client not found</h1><p className="muted">This client is not present in the current authorized dataset.</p></main>;
  const clientContacts = contacts.filter((contact) => contact.clientId === clientId);
  return <main><p className="eyebrow">Client detail · cached</p><h1>{client.displayName}</h1><p className="muted">{[client.familyName, client.locality, client.city].filter(Boolean).join(" · ") || "Location pending"}</p>{canEdit && <ClientEditForm key={client.id} client={client} onSave={onSave} />}<section className="panel"><h2>Record</h2><p className="muted">State: {client.recordState ?? "ACTIVE"}</p><p className="muted">Version: {client.version}</p></section><section className="panel"><h2>Contacts</h2>{clientContacts.length ? clientContacts.map((contact) => <p className="muted" key={contact.id}>{contact.contactType}: {contact.contactValue}{contact.isPrimary ? " · Primary" : ""}{contact.whatsAppEnabled ? " · WhatsApp" : ""}</p>) : <p className="muted">No contacts in the authorized cache.</p>}</section></main>;
}

function ClientDetailRoute({ clients, contacts, canEdit, onSave }: { clients: ClientRecord[]; contacts: ClientContactRecord[]; canEdit: boolean; onSave: (clientId: string, version: number, patch: { displayName: string; locality?: string }) => Promise<void> }) {
  const { clientId = "" } = useParams();
  return <ClientDetailView clientId={clientId} clients={clients} contacts={contacts} canEdit={canEdit} onSave={onSave} />;
}

function EventEditForm({ event, onSave }: { event: EventSummary; onSave: (eventId: string, version: number, patch: { title: string; lifecycleStatus: EventSummary["lifecycleStatus"]; clientConfirmationStatus: NonNullable<EventSummary["clientConfirmationStatus"]> }) => Promise<void> }) {
  const [title, setTitle] = useState(event.title);
  const [lifecycleStatus, setLifecycleStatus] = useState(event.lifecycleStatus);
  const [clientConfirmationStatus, setClientConfirmationStatus] = useState<NonNullable<EventSummary["clientConfirmationStatus"]>>(event.clientConfirmationStatus ?? "UNKNOWN");
  const [saveState, setSaveState] = useState<"IDLE" | "SAVED" | "ERROR">("IDLE");
  const save = async (formEvent: FormEvent) => { formEvent.preventDefault(); if (!title.trim()) return; try { await onSave(event.id, event.version, { title: title.trim(), lifecycleStatus, clientConfirmationStatus }); setSaveState("SAVED"); } catch { setSaveState("ERROR"); } };
  return <form className="panel" onSubmit={save}><h2>Edit ceremony</h2><label>Title<input aria-label="Ceremony title" value={title} onChange={(item) => setTitle(item.target.value)} /></label><label>Lifecycle<select aria-label="Lifecycle status" value={lifecycleStatus} onChange={(item) => setLifecycleStatus(item.target.value as EventSummary["lifecycleStatus"])}>{["INQUIRY", "TENTATIVE", "CONFIRMED", "COMPLETED", "CANCELLED"].map((status) => <option key={status}>{status}</option>)}</select></label><label>Client confirmation<select aria-label="Client confirmation status" value={clientConfirmationStatus} onChange={(item) => setClientConfirmationStatus(item.target.value as NonNullable<EventSummary["clientConfirmationStatus"]>)}>{["UNKNOWN", "PENDING", "CONFIRMED", "NEEDS_FOLLOW_UP", "CANCELLED_BY_CLIENT"].map((status) => <option key={status}>{status}</option>)}</select></label><button type="submit">Save ceremony changes</button>{saveState === "SAVED" && <p className="muted">Saved locally and queued for server synchronization.</p>}{saveState === "ERROR" && <p className="reason">Change could not be queued. No authoritative data was changed.</p>}</form>;
}

function AssignmentEditForm({ assignment, onSave }: { assignment: AssignmentRecord; onSave: (assignmentId: string, version: number, patch: { assignmentStatus: AssignmentStatus; assistantNote?: string }) => Promise<void> }) {
  const [status, setStatus] = useState<AssignmentStatus>(assignment.assignmentStatus);
  const [note, setNote] = useState(assignment.assistantNote ?? "");
  const [saveState, setSaveState] = useState<"IDLE" | "SAVED" | "ERROR">("IDLE");
  const save = async (event: FormEvent) => { event.preventDefault(); try { await onSave(assignment.id, assignment.version, { assignmentStatus: status, assistantNote: note.trim() || undefined }); setSaveState("SAVED"); } catch { setSaveState("ERROR"); } };
  return <form className="assignment-form" onSubmit={save}><label>Status<select aria-label={`Assignment status ${assignment.id}`} value={status} onChange={(item) => setStatus(item.target.value as AssignmentStatus)}>{["PENDING", "CONFIRMED", "NEEDS_CLARIFICATION", "UNAVAILABLE", "COMPLETED"].map((value) => <option key={value}>{value}</option>)}</select></label><label>Assistant note<textarea aria-label={`Assistant note ${assignment.id}`} value={note} onChange={(item) => setNote(item.target.value)} /></label><button type="submit">Save assignment</button>{saveState === "SAVED" && <p className="muted">Saved locally; event coverage will recalculate after synchronization.</p>}{saveState === "ERROR" && <p className="reason">Assignment change could not be queued.</p>}</form>;
}

function CommunicationActions({ event, contact, onLaunch }: { event: EventSummary; contact?: ClientContactRecord; onLaunch: (eventId: string, channel: OutreachChannel) => Promise<void> }) {
  const [message, setMessage] = useState<string>();
  const phone = contact?.contactType === "PHONE" ? contact.contactValue : undefined;
  const email = contact?.contactType === "EMAIL" ? contact.contactValue : undefined;
  const run = async (channel: OutreachChannel) => { try { await onLaunch(event.id, channel); const target = channel === "PHONE" && phone ? `tel:${phone}` : channel === "EMAIL" && email ? `mailto:${email}` : channel === "WHATSAPP" && phone ? `https://wa.me/${phone.replace(/\D/g, "")}` : undefined; if (target && typeof window !== "undefined") { try { window.open(target, "_blank", "noopener,noreferrer"); } catch { /* popup policy is outside the application log */ } } setMessage(`Last ${channel.toLowerCase()} outreach launched just now`); } catch { setMessage("Outreach action could not be recorded; no delivery was claimed."); } };
  return <section className="panel"><h2>Communication Hub</h2><p className="muted">Actions record that communication was launched; they do not confirm delivery or an answered call.</p><div className="row-actions">{phone && <><button type="button" className="secondary" onClick={() => void run("PHONE")}>Call</button>{contact?.whatsAppEnabled && <button type="button" className="secondary" onClick={() => void run("WHATSAPP")}>WhatsApp</button>}</>}{email && <button type="button" className="secondary" onClick={() => void run("EMAIL")}>Email</button>}{event.mapsUrl && <a className="button-link" href={event.mapsUrl} target="_blank" rel="noreferrer">Map</a>}</div>{message && <p className="muted">{message}</p>}</section>;
}

function EventDetailView({ eventId, events, assignments, contacts, canEdit, editableColleagueId, onSave, onSaveAssignment, onLaunch }: { eventId: string; events: EventSummary[]; assignments: AssignmentRecord[]; contacts: ClientContactRecord[]; canEdit: boolean; editableColleagueId?: string; onSave: (eventId: string, version: number, patch: { title: string; lifecycleStatus: EventSummary["lifecycleStatus"]; clientConfirmationStatus: NonNullable<EventSummary["clientConfirmationStatus"]> }) => Promise<void>; onSaveAssignment: (assignmentId: string, version: number, patch: { assignmentStatus: AssignmentStatus; assistantNote?: string }) => Promise<void>; onLaunch: (eventId: string, channel: OutreachChannel) => Promise<void> }) {
  const event = events.find((item) => item.id === eventId);
  if (!event) return <main><p className="eyebrow">Authorized cache</p><h1>Ceremony not found</h1><p className="muted">This ceremony is not present in the current authorized dataset.</p></main>;
  const eventAssignments = assignments.filter((assignment) => assignment.eventId === eventId);
  const contact = event.clientId ? contacts.find((item) => item.clientId === event.clientId && item.isPrimary) ?? contacts.find((item) => item.clientId === event.clientId) : undefined;
  return <main><p className="eyebrow">Ceremony detail · cached</p><h1>{event.title}</h1><p className="muted">{event.time} · {event.client} · {event.location}</p><CommunicationActions event={event} contact={contact} onLaunch={onLaunch} />{canEdit && <EventEditForm key={event.id} event={event} onSave={onSave} />}<section className="panel"><h2>State breakdown</h2><p className="muted">Lifecycle: {event.lifecycleStatus}</p><p className="muted">Client confirmation: {event.clientConfirmationStatus ?? "UNKNOWN"}</p><p className="muted">Assistant coverage: {event.coverageStatus ?? "NOT_EVALUATED"}</p><p className="muted">Readiness: {event.readinessStatus}</p>{event.reason && <p className="reason">Why: {event.reason}</p>}</section><section className="panel"><h2>Assignments</h2>{eventAssignments.length ? eventAssignments.map((assignment) => { const canEditAssignment = canEdit || assignment.colleagueId === editableColleagueId; return <article className="assignment-row" key={assignment.id}><strong>{assignment.assignedRole}</strong><span className="muted">{assignment.assignmentStatus} · {assignment.assistantNote ?? "No note"}</span>{canEditAssignment && <AssignmentEditForm assignment={assignment} onSave={onSaveAssignment} />}</article>; }) : <p className="muted">No assignment is present in the authorized cache.</p>}</section></main>;
}

function EventDetailRoute({ events, assignments, contacts, canEdit, editableColleagueId, onSave, onSaveAssignment, onLaunch }: { events: EventSummary[]; assignments: AssignmentRecord[]; contacts: ClientContactRecord[]; canEdit: boolean; editableColleagueId?: string; onSave: (eventId: string, version: number, patch: { title: string; lifecycleStatus: EventSummary["lifecycleStatus"]; clientConfirmationStatus: NonNullable<EventSummary["clientConfirmationStatus"]> }) => Promise<void>; onSaveAssignment: (assignmentId: string, version: number, patch: { assignmentStatus: AssignmentStatus; assistantNote?: string }) => Promise<void>; onLaunch: (eventId: string, channel: OutreachChannel) => Promise<void> }) {
  const { eventId = "" } = useParams();
  return <EventDetailView eventId={eventId} events={events} assignments={assignments} contacts={contacts} canEdit={canEdit} editableColleagueId={editableColleagueId} onSave={onSave} onSaveAssignment={onSaveAssignment} onLaunch={onLaunch} />;
}

function TaskEditForm({ task, onSave }: { task: TaskRecord; onSave: (taskId: string, version: number, patch: { taskStatus: TaskStatus; waitingOn?: string; note?: string }) => Promise<void> }) {
  const [status, setStatus] = useState<TaskStatus>(task.status);
  const [waitingOn, setWaitingOn] = useState(task.waitingOn ?? "");
  const [note, setNote] = useState(task.note ?? "");
  const [saveState, setSaveState] = useState<"IDLE" | "SAVED" | "ERROR">("IDLE");
  const save = async (event: FormEvent) => { event.preventDefault(); try { await onSave(task.id, task.version, { taskStatus: status, waitingOn: waitingOn.trim() || undefined, note: note.trim() || undefined }); setSaveState("SAVED"); } catch { setSaveState("ERROR"); } };
  return <form className="panel" onSubmit={save}><h2>Update task</h2><label>Status<select aria-label="Task status" value={status} onChange={(item) => setStatus(item.target.value as TaskStatus)}>{["OPEN", "IN_PROGRESS", "WAITING", "DONE", "CANCELLED"].map((value) => <option key={value}>{value}</option>)}</select></label><label>Waiting on<input aria-label="Waiting on" value={waitingOn} onChange={(item) => setWaitingOn(item.target.value)} /></label><label>Note<textarea aria-label="Task note" value={note} onChange={(item) => setNote(item.target.value)} /></label><button type="submit">Save task progress</button>{saveState === "SAVED" && <p className="muted">Saved locally and queued for server synchronization.</p>}{saveState === "ERROR" && <p className="reason">Task change could not be queued.</p>}</form>;
}

function TaskDetailView({ taskId, tasks, canEdit, onSave }: { taskId: string; tasks: TaskRecord[]; canEdit: boolean; onSave: (taskId: string, version: number, patch: { taskStatus: TaskStatus; waitingOn?: string; note?: string }) => Promise<void> }) {
  const task = tasks.find((item) => item.id === taskId);
  if (!task) return <main><p className="eyebrow">Authorized cache</p><h1>Task not found</h1><p className="muted">This task is not present in the current authorized dataset.</p></main>;
  return <main><p className="eyebrow">Task detail · cached</p><h1>{task.title}</h1><p className="muted">{task.relatedEntityType}{task.relatedEntityId ? ` · ${task.relatedEntityId}` : ""}{task.isBlocking ? " · Blocking" : ""}</p><section className="panel"><h2>Task state</h2><p className="muted">Status: {task.status}</p>{task.waitingOn && <p className="reason">Waiting for: {task.waitingOn}</p>}{task.note && <p className="muted">Note: {task.note}</p>}<p className="muted">Version: {task.version}</p></section>{canEdit && <TaskEditForm key={task.id} task={task} onSave={onSave} />}</main>;
}

function TaskDetailRoute({ tasks, canEdit, editableUserId, onSave }: { tasks: TaskRecord[]; canEdit: boolean; editableUserId?: string; onSave: (taskId: string, version: number, patch: { taskStatus: TaskStatus; waitingOn?: string; note?: string }) => Promise<void> }) {
  const { taskId = "" } = useParams();
  const task = tasks.find((item) => item.id === taskId);
  return <TaskDetailView taskId={taskId} tasks={tasks} canEdit={canEdit || Boolean(task?.assignedUserId && task.assignedUserId === editableUserId)} onSave={onSave} />;
}

function IntakePromotionForm({ request, clients, onPromote }: { request: IntakeRequestRecord; clients: ClientRecord[]; onPromote: (mappedFields: Record<string, unknown>) => Promise<void> }) {
  const [displayName, setDisplayName] = useState(request.clientName ?? "");
  const [familyName, setFamilyName] = useState("");
  const [phone, setPhone] = useState("");
  const [whatsAppEnabled, setWhatsAppEnabled] = useState(true);
  const [recordState, setRecordState] = useState("INCOMPLETE");
  const [clientId, setClientId] = useState(clients[0]?.id ?? "");
  const [title, setTitle] = useState(request.clientName ? `Fictional request · ${request.clientName}` : "");
  const [date, setDate] = useState(request.requestedDate ?? "");
  const [time, setTime] = useState(request.requestedTime ?? "");
  const [location, setLocation] = useState("");
  const [saveState, setSaveState] = useState<string>();
  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (request.requestType === "NEW_CLIENT") {
      const digits = phone.replace(/\D/g, "");
      if ((!displayName.trim() && !familyName.trim()) || digits.length < 7 || digits.length > 15) { setSaveState("A display or family name and a usable phone are required."); return; }
      try { await onPromote({ displayName: displayName.trim() || undefined, familyName: familyName.trim() || undefined, recordState, contacts: [{ contact_type: "PHONE", contact_value: phone.trim(), is_primary: true, whatsapp_enabled: whatsAppEnabled }] }); setSaveState("Promotion saved locally and queued for authoritative validation."); } catch { setSaveState("Promotion could not be queued."); }
      return;
    }
    if (request.requestType === "NEW_EVENT") {
      if (!clientId || !title.trim() || !date || !time) { setSaveState("An existing client, title, date, and time are required."); return; }
      try { await onPromote({ client_id: clientId, title: title.trim(), start_datetime_utc: new Date(`${date}T${time}:00+05:30`).toISOString(), timezone: "Asia/Kolkata", location: location.trim() || undefined, location_pending: !location.trim(), lifecycle_status: "TENTATIVE", client_confirmation_status: "UNKNOWN", calendar_projection_required: false }); setSaveState("Promotion saved locally and queued for authoritative validation."); } catch { setSaveState("Promotion could not be queued."); }
    }
  };
  if (request.requestType === "UPDATE_REQUEST") return <p className="muted">UPDATE_REQUEST promotion requires an explicit domain mapping and is not available from this form.</p>;
  return <form className="panel" onSubmit={submit}><h2>Map before promotion</h2>{request.requestType === "NEW_CLIENT" ? <><label>Display name<input aria-label="Mapped display name" value={displayName} onChange={(item) => setDisplayName(item.target.value)} /></label><label>Family name<input aria-label="Mapped family name" value={familyName} onChange={(item) => setFamilyName(item.target.value)} /></label><label>Usable phone<input aria-label="Mapped phone" value={phone} onChange={(item) => setPhone(item.target.value)} /></label><label>Record state<select aria-label="Mapped record state" value={recordState} onChange={(item) => setRecordState(item.target.value)}><option>INCOMPLETE</option><option>ACTIVE</option></select></label><label><input type="checkbox" checked={whatsAppEnabled} onChange={(item) => setWhatsAppEnabled(item.target.checked)} /> WhatsApp enabled</label></> : <><label>Existing client<select aria-label="Mapped event client" value={clientId} onChange={(item) => setClientId(item.target.value)}>{clients.map((client) => <option key={client.id} value={client.id}>{client.displayName}</option>)}</select></label><label>Event title<input aria-label="Mapped event title" value={title} onChange={(item) => setTitle(item.target.value)} /></label><label>Requested date<input aria-label="Mapped event date" type="date" value={date} onChange={(item) => setDate(item.target.value)} /></label><label>Requested time<input aria-label="Mapped event time" type="time" value={time} onChange={(item) => setTime(item.target.value)} /></label><label>Location<input aria-label="Mapped event location" value={location} onChange={(item) => setLocation(item.target.value)} /></label></>}<button type="submit">Promote with mapped fields</button>{saveState && <p className={saveState.includes("required") || saveState.includes("could not") ? "reason" : "muted"}>{saveState}</p>}</form>;
}

function IntakeDetailView({ intakeId, requests, clients, canReview, onReview }: { intakeId: string; requests: IntakeRequestRecord[]; clients: ClientRecord[]; canReview: boolean; onReview: (intakeId: string, version: number, action: "REVIEW" | "REJECT" | "PROMOTE", mappedFields?: Record<string, unknown>) => Promise<void> }) {
  const [message, setMessage] = useState<string>();
  const request = requests.find((item) => item.id === intakeId);
  if (!request) return <main><p className="eyebrow">Admin review queue</p><h1>Intake request not found</h1><p className="muted">This request is not present in the current authorized cache.</p></main>;
  const run = async (action: "REVIEW" | "REJECT" | "PROMOTE", mappedFields?: Record<string, unknown>) => { try { await onReview(request.id, request.version, action, mappedFields); setMessage(`Saved locally and queued for ${action.toLowerCase()}.`); } catch { setMessage("Review action could not be queued."); } };
  return <main><p className="eyebrow">Quarantined intake · cached</p><h1>{request.clientName ?? request.requestType}</h1><p className="muted">{request.requestType} · {request.submitterName ?? "Submitter not supplied"}</p><section className="panel"><h2>Review state</h2><p className="muted">Status: {request.intakeStatus}</p><p className="muted">Requested date: {request.requestedDate ?? "Not supplied"}</p><p className="muted">Version: {request.version}</p>{request.notes && <p className="reason">Notes: {request.notes}</p>}{canReview && <div className="row-actions"><button type="button" onClick={() => void run("REVIEW")}>Mark in review</button><button type="button" className="secondary" onClick={() => void run("REJECT")}>Reject request</button></div>}{message && <p className="muted">{message}</p>}</section>{canReview && <IntakePromotionForm request={request} clients={clients} onPromote={(mappedFields) => run("PROMOTE", mappedFields)} />}<p className="muted">Promotion is explicit and validation-backed; viewing this request does not create a client or event.</p></main>;
}

function IntakeDetailRoute({ requests, clients, canReview, onReview }: { requests: IntakeRequestRecord[]; clients: ClientRecord[]; canReview: boolean; onReview: (intakeId: string, version: number, action: "REVIEW" | "REJECT" | "PROMOTE", mappedFields?: Record<string, unknown>) => Promise<void> }) { const { intakeId = "" } = useParams(); return <IntakeDetailView intakeId={intakeId} requests={requests} clients={clients} canReview={canReview} onReview={onReview} />; }

function More({ sync, tasks, intakeRequests, conflicts, onReviewConflict, outbox, onRetry }: { sync?: SyncState; tasks: TaskRecord[]; intakeRequests: IntakeRequestRecord[]; conflicts: ConflictRecord[]; onReviewConflict: (conflictId: string, version: number, status: OperationalConflictStatus) => Promise<void>; outbox: OutboxSnapshot; onRetry: (requestId: string) => void }) {
  return <main><p className="eyebrow">System status</p><h1>More</h1><section className="panel"><h2>Last sync</h2><p className="muted">{sync?.lastSyncAt ? new Date(sync.lastSyncAt).toLocaleString() : "Not synchronized yet"}</p><p className="muted">Dataset: {sync?.datasetGeneration ?? "local fixture"}</p></section><section className="panel"><h2>Tasks</h2>{tasks.length ? tasks.map((task) => <p className="muted" key={task.id}><Link to={`/tasks/${task.id}`}>{task.title}</Link> · {task.status}{task.waitingOn ? ` · Waiting for ${task.waitingOn}` : ""}</p>) : <p className="muted">No open tasks in the authorized cache.</p>}</section><section className="panel"><h2>Operational risks</h2>{conflicts.length ? conflicts.map((conflict) => <div className="attention" key={conflict.id}><strong>{conflict.severity} · {conflict.conflictType} · {conflict.status}</strong><span>{conflict.reason} Suggested action: {conflict.suggestedAction}</span><div className="row-actions">{conflict.status === "OPEN" && <button type="button" className="secondary" onClick={() => void onReviewConflict(conflict.id, conflict.version, "ACKNOWLEDGED")}>Acknowledge</button>}{conflict.status !== "RESOLVED" && conflict.status !== "DISMISSED" && <><button type="button" onClick={() => void onReviewConflict(conflict.id, conflict.version, "RESOLVED")}>Resolve</button><button type="button" className="secondary" onClick={() => void onReviewConflict(conflict.id, conflict.version, "DISMISSED")}>Dismiss</button></>}</div></div>) : <p className="muted">No operational risks in the authorized cache.</p>}</section><section className="panel"><h2>Intake review queue</h2>{intakeRequests.length ? intakeRequests.map((request) => <p className="muted" key={request.id}><Link to={`/intake/${request.id}`}>{request.clientName ?? request.requestType}</Link> · {request.intakeStatus}</p>) : <p className="muted">No intake requests in the authorized cache.</p>}</section><section className="panel"><h2>Offline changes</h2>{outbox.pending ? <p className="muted">{outbox.pending} change{outbox.pending === 1 ? "" : "s"} waiting to sync{outbox.scheduledRetry ? ` · ${outbox.scheduledRetry} scheduled for retry` : ""}.</p> : <p className="muted">No pending offline changes.</p>}{outbox.needsReview > 0 && <><p className="reason">{outbox.needsReview} change{outbox.needsReview === 1 ? "" : "s"} need review before retry.</p>{outbox.needsReviewIds.map((requestId) => <button key={requestId} type="button" onClick={() => onRetry(requestId)}>Retry reviewed change</button>)}</>}</section></main>;
}

function SessionBoundary({ session, workspaceError }: { session: Exclude<SessionState, { status: "FIXTURE" }>; workspaceError?: unknown }) {
  if (session.status === "LOADING") return <main><p className="eyebrow">Secure session</p><h1>Checking session</h1><p className="muted">Verifying access before loading authorized data.</p></main>;
  if (session.status === "AUTH_REQUIRED") return <main><p className="eyebrow">Secure session</p><h1>Sign-in required</h1><p className="muted">No valid application session was found. Sign in with the configured Google Identity flow to continue.</p></main>;
  if (session.status === "ERROR") return <main><p className="eyebrow">Secure session</p><h1>Session unavailable</h1><p className="muted">The application could not verify the current session. Try again when the API is available.</p></main>;
  if (workspaceError) return <main><p className="eyebrow">Authorized session</p><h1>Cache unavailable</h1><p className="muted">Your session is valid, but the authorized cache could not be initialized. Try again when the API is available.</p></main>;
  return <main><p className="eyebrow">Authorized session</p><h1>Preparing your workspace</h1><p className="muted">Signed in as {session.user.displayName}. Authorized cache bootstrap will load before operational data is shown.</p></main>;
}

export default function App() {
  const [role, setRole] = useState<Role>("ADMIN");
  const fixtureMode = !import.meta.env.VITE_API_ORIGIN;
  const [session, setSession] = useState<SessionState>(fixtureMode ? { status: "FIXTURE" } : { status: "LOADING" });
  const [workspaceReady, setWorkspaceReady] = useState(fixtureMode);
  const [workspaceError, setWorkspaceError] = useState<unknown>();
  const authenticatedUser = session.status === "AUTHENTICATED" ? session.user : undefined;
  const sessionSubject = authenticatedUser?.googleSubject ?? "";
  const [events, setEvents] = useState<EventSummary[]>([]);
  const [clients, setClients] = useState<ClientRecord[]>([]);
  const [clientDetails, setClientDetails] = useState<ClientContactRecord[]>([]);
  const [assignments, setAssignments] = useState<AssignmentRecord[]>([]);
  const [tasks, setTasks] = useState<TaskRecord[]>([]);
  const [intakeRequests, setIntakeRequests] = useState<IntakeRequestRecord[]>([]);
  const [conflicts, setConflicts] = useState<ConflictRecord[]>([]);
  const [sync, setSync] = useState<SyncState>();
  const [outbox, setOutbox] = useState<OutboxSnapshot>({ pending: 0, needsReview: 0, scheduledRetry: 0, needsReviewIds: [] });
  const dbRef = useRef<VadhiyarDatabase | undefined>(undefined);
  useEffect(() => { if (fixtureMode) return; let cancelled = false; void resolveSession().then((next) => { if (!cancelled) setSession(next); }); return () => { cancelled = true; }; }, [fixtureMode]);
  useEffect(() => {
    if (session.status !== "FIXTURE" && session.status !== "AUTHENTICATED") return;
    let db: VadhiyarDatabase | undefined; let cancelled = false;
    const refresh = async (database: VadhiyarDatabase) => { const [nextEvents, nextClients, nextClientDetails, nextAssignments, nextTasks, nextIntakeRequests, nextConflicts, nextSync, nextOutbox] = await Promise.all([database.events.toArray(), database.clients.toArray(), database.clientDetails.toArray(), database.assignments.toArray(), database.tasks.toArray(), database.intakeRequests.toArray(), database.detectedConflicts.toArray(), database.syncState.get("current"), readOutboxSnapshot(database)]); if (!cancelled) { setEvents(nextEvents); setClients(nextClients); setClientDetails(nextClientDetails); setAssignments(nextAssignments); setTasks(nextTasks); setIntakeRequests(nextIntakeRequests); setConflicts(nextConflicts); setSync(nextSync); setOutbox(nextOutbox); } };
    const load = async () => { db = session.status === "FIXTURE" ? new VadhiyarDatabase({ environment: "local", googleSubject: "fixture-user", datasetGeneration: "fixture" }) : (await bootstrapAuthenticatedCache(authenticatedUser!)).db; dbRef.current = db; if (session.status === "FIXTURE") await seedLocalFixtures(db, role); await refresh(db); if (!cancelled) setWorkspaceReady(true); await reconcileInBackground(db); await flushOutboxInBackground(db); await refresh(db); };
    void load().catch((error: unknown) => { if (!cancelled) { setWorkspaceError(error); console.error(error); } });
    return () => { cancelled = true; if (dbRef.current === db) dbRef.current = undefined; void db?.close(); };
  }, [role, session.status, sessionSubject, authenticatedUser]);
  if (session.status !== "FIXTURE" && !(session.status === "AUTHENTICATED" && workspaceReady)) return <div className="app"><SessionBoundary session={session} workspaceError={workspaceError} /></div>;
  const effectiveRole = session.status === "AUTHENTICATED" ? session.user.role : role;
  const retryReview = async (requestId: string) => { const db = dbRef.current; if (!db) return; await retryMutation(db, requestId); setOutbox(await readOutboxSnapshot(db)); };
  const saveClient = async (clientId: string, version: number, patch: { displayName: string; locality?: string }) => { const db = dbRef.current; if (!db) throw new Error("CACHE_UNAVAILABLE"); const requestId = globalThis.crypto?.randomUUID?.() ?? `client-update-${Date.now()}`; await enqueueMutation(db, { requestId, entityType: "clients", entityId: clientId, operation: "UPDATE", baseVersion: version, payload: patch }, true); const updated = await db.clients.get(clientId); if (updated) setClients((current) => current.map((item) => item.id === clientId ? updated : item)); setOutbox(await readOutboxSnapshot(db)); };
  const saveEvent = async (eventId: string, version: number, patch: { title: string; lifecycleStatus: EventSummary["lifecycleStatus"]; clientConfirmationStatus: NonNullable<EventSummary["clientConfirmationStatus"]> }) => { const db = dbRef.current; if (!db) throw new Error("CACHE_UNAVAILABLE"); const requestId = globalThis.crypto?.randomUUID?.() ?? `event-update-${Date.now()}`; await enqueueMutation(db, { requestId, entityType: "events", entityId: eventId, operation: "UPDATE", baseVersion: version, payload: patch }, true); const updated = await db.events.get(eventId); if (updated) setEvents((current) => current.map((item) => item.id === eventId ? updated : item)); setOutbox(await readOutboxSnapshot(db)); };
  const saveAssignment = async (assignmentId: string, version: number, patch: { assignmentStatus: AssignmentStatus; assistantNote?: string }) => { const db = dbRef.current; if (!db) throw new Error("CACHE_UNAVAILABLE"); const requestId = globalThis.crypto?.randomUUID?.() ?? `assignment-update-${Date.now()}`; await enqueueMutation(db, { requestId, entityType: "assignments", entityId: assignmentId, operation: "UPDATE", baseVersion: version, payload: patch }, true); const updated = await db.assignments.get(assignmentId); if (updated) setAssignments((current) => current.map((item) => item.id === assignmentId ? updated : item)); setOutbox(await readOutboxSnapshot(db)); };
  const saveTask = async (taskId: string, version: number, patch: { taskStatus: TaskStatus; waitingOn?: string; note?: string }) => { const db = dbRef.current; if (!db) throw new Error("CACHE_UNAVAILABLE"); const requestId = globalThis.crypto?.randomUUID?.() ?? `task-update-${Date.now()}`; await enqueueMutation(db, { requestId, entityType: "tasks", entityId: taskId, operation: "UPDATE", baseVersion: version, payload: patch }, true); const updated = await db.tasks.get(taskId); if (updated) setTasks((current) => current.map((item) => item.id === taskId ? updated : item)); setOutbox(await readOutboxSnapshot(db)); };
  const reviewIntake = async (intakeId: string, version: number, action: "REVIEW" | "REJECT" | "PROMOTE", mappedFields: Record<string, unknown> = {}) => { const db = dbRef.current; if (!db) throw new Error("CACHE_UNAVAILABLE"); const requestId = globalThis.crypto?.randomUUID?.() ?? `intake-review-${Date.now()}`; await enqueueMutation(db, { requestId, entityType: "intakeRequests", entityId: intakeId, operation: "UPDATE", baseVersion: version, payload: { action, mappedFields } }); setOutbox(await readOutboxSnapshot(db)); };
  const reviewConflict = async (conflictId: string, version: number, status: OperationalConflictStatus) => { const db = dbRef.current; if (!db) throw new Error("CACHE_UNAVAILABLE"); const requestId = globalThis.crypto?.randomUUID?.() ?? `conflict-status-${Date.now()}`; const current = await db.detectedConflicts.get(conflictId); await enqueueMutation(db, { requestId, entityType: "detectedConflicts", entityId: conflictId, operation: "UPDATE", baseVersion: version, payload: { conflictStatus: status } }); if (current) { const optimistic = { ...current, status }; await db.detectedConflicts.put(optimistic); setConflicts((items) => items.map((item) => item.id === conflictId ? optimistic : item)); } setOutbox(await readOutboxSnapshot(db)); };
  const launchOutreach = async (eventId: string, channel: OutreachChannel) => { const origin = import.meta.env.VITE_API_ORIGIN; if (origin) await recordOutreachLaunch(origin, { entityType: "EVENT", entityId: eventId, channel, context: { surface: "event-detail" } }); };
  const editableColleagueId = session.status === "AUTHENTICATED" ? session.user.colleagueId ?? undefined : effectiveRole === "ASSISTANT" ? "colleague-ramesh" : undefined;
  const editableUserId = session.status === "AUTHENTICATED" ? session.user.userId : effectiveRole === "ASSISTANT" ? "fixture-assistant" : undefined;
  return <BrowserRouter><div className="app"><header><span className="brand">Vadhiyar Calendar</span>{session.status === "FIXTURE" ? <label>Role <select aria-label="Role" value={role} onChange={(e) => setRole(e.target.value as Role)}><option>ADMIN</option><option>ASSISTANT</option></select></label> : <span className="muted">{session.user.displayName}</span>}</header><Routes><Route path="/" element={<Home role={effectiveRole} events={events} tasks={tasks} />} /><Route path="/today" element={<FieldMode title="Today" events={events.slice(0, 1)} />} /><Route path="/week" element={<FieldMode title="This Week" events={events} />} /><Route path="/clients" element={<Clients clients={clients} />} /><Route path="/clients/:clientId" element={<ClientDetailRoute clients={clients} contacts={clientDetails} canEdit={effectiveRole === "ADMIN"} onSave={saveClient} />} /><Route path="/events/:eventId" element={<EventDetailRoute events={events} assignments={assignments} contacts={clientDetails} canEdit={effectiveRole === "ADMIN"} editableColleagueId={editableColleagueId} onSave={saveEvent} onSaveAssignment={saveAssignment} onLaunch={launchOutreach} />} /><Route path="/tasks/:taskId" element={<TaskDetailRoute tasks={tasks} canEdit={effectiveRole === "ADMIN"} editableUserId={editableUserId} onSave={saveTask} />} /><Route path="/intake/:intakeId" element={<IntakeDetailRoute requests={intakeRequests} clients={clients} canReview={effectiveRole === "ADMIN"} onReview={reviewIntake} />} /><Route path="/more" element={<More sync={sync} tasks={tasks} conflicts={effectiveRole === "ADMIN" ? conflicts : []} intakeRequests={effectiveRole === "ADMIN" ? intakeRequests : []} onReviewConflict={reviewConflict} outbox={outbox} onRetry={retryReview} />} /></Routes><nav>{[["/", "Home"], ["/today", "Today"], ["/week", "This Week"], ["/clients", "Clients"], ["/more", "More"]].map(([path, label]) => <NavLink key={path} to={path} end={path === "/"}>{label}</NavLink>)}</nav></div></BrowserRouter>;
}
