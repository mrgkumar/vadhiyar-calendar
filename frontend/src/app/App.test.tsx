import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import App from "./App";
import { VadhiyarDatabase } from "../db/database";

describe("foundation shell", () => { it("renders primary navigation", async () => { render(<App />); expect(screen.getByText("Home")).toBeInTheDocument(); expect(await screen.findByText("Command Center")).toBeInTheDocument(); }); });

describe("Panchangam overview", () => {
  it("opens the dedicated Panchangam workspace from the persistent header shortcut", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "Open Panchangam" }));
    expect(await screen.findByRole("heading", { name: "Panchangam", level: 1 })).toBeInTheDocument();
    expect(await screen.findByTestId("panchangam-overview")).toBeInTheDocument();
  }, 30000);

  it("shows the cached demo Thanjavur reference in More", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "More" }));
    expect(await screen.findByTestId("panchangam-overview")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Panchangam", level: 2 })).toBeInTheDocument();
    expect(screen.getAllByText(/Thanjavur/).length).toBeGreaterThan(0);
    const today = new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Kolkata", year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date());
    expect(await screen.findByDisplayValue(today, {}, { timeout: 30000 })).toBeInTheDocument();
    expect((await screen.findAllByText(/சுக்ல|கிருஷ்ண/, {}, { timeout: 5000 })).length).toBeGreaterThan(0);
    expect((await screen.findAllByText(/அசுவினி|பரணி|கார்த்திகை|திருவோண|அவிட்டம்|சதயம்/, {}, { timeout: 5000 })).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Vakya Panchangam/).length).toBeGreaterThan(0);
    expect(screen.getByText(/Tithi transition/)).toBeInTheDocument();
    expect(screen.getByText(/Nakshatra transition/)).toBeInTheDocument();
    expect(screen.getAllByText(/முந்தையது:/).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/அடுத்தது:/).length).toBeGreaterThan(0);
    expect(screen.getByRole("region", { name: "நாள் காலவரிசை" })).toBeInTheDocument();
    expect(screen.getByText("திதி")).toBeInTheDocument();
    expect(screen.getByText("நட்சத்திரம்")).toBeInTheDocument();
    expect(screen.getByText("சங்கல்பம் · Sankalpam")).toBeInTheDocument();
    expect(screen.getByText("Margashirsha")).toBeInTheDocument();
    expect(screen.getByText("Mārgaḻi")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Panchangam language"), { target: { value: "en" } });
    expect(screen.getByText("View date")).toBeInTheDocument();
    expect(screen.getByText(/Use this Panchanga context|சங்கல்பம் தயாரிக்க/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Next day" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("link", { name: "Home" }));
  }, 30000);
});

describe("lead command center", () => {
  it("surfaces cached operational attention categories", async () => {
    render(<App />);
    expect(await screen.findByText("Smart Daily Brief", {}, { timeout: 30000 })).toBeInTheDocument();
    expect(await screen.findByText("Upanayanam")).toBeInTheDocument();
    expect(screen.getByText("Needs attention")).toBeInTheDocument();
    expect(screen.getByText("Demo travel buffer requires review. Suggested action: Review the assignment schedule.")).toBeInTheDocument();
    expect(screen.getByText("Calendar projection · FAILED")).toBeInTheDocument();
    expect(screen.getByText("Intake review · Demo Intake Family")).toBeInTheDocument();
    expect(screen.getByText("Demo Amavasya observance · Series Health WARNING")).toBeInTheDocument();
    expect(screen.getByText("Suggested next actions")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Review Upanayanam" })).toHaveAttribute("href", "/events/fixture-2");
    expect(screen.getByText("Suggestions are navigation-only; authoritative changes require explicit acceptance.")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("link", { name: "More" }));
    expect(await screen.findByText(/Last generated/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("link", { name: "Home" }));
  }, 30000);
});

describe("cache-first role views", () => {
  it("shows assistant assigned-first home and compact field actions", async () => {
    render(<App />);
    fireEvent.change(screen.getByLabelText("Role"), { target: { value: "ASSISTANT" } });
    expect(await screen.findByText("My Assigned Ceremonies", {}, { timeout: 30000 })).toBeInTheDocument();
    expect((await screen.findAllByTestId("compact-event-row"))[0]).toBeInTheDocument();
    expect(screen.getByText("View")).toBeInTheDocument();
    expect(screen.getByText("Map")).toBeInTheDocument();
    expect(screen.getByText("WhatsApp")).toBeInTheDocument();
  }, 30000);

  it("launches Map and WhatsApp targets from compact field actions", async () => {
    const open = vi.spyOn(window, "open").mockImplementation(() => null);
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "Today" }));
    fireEvent.click((await screen.findAllByRole("button", { name: "Map" }))[0]);
    fireEvent.click((await screen.findAllByRole("button", { name: "WhatsApp" }))[0]);
    await waitFor(() => expect(open).toHaveBeenCalledWith("https://maps.example.test/demo-whitefield", "_blank", "noopener,noreferrer"));
    await waitFor(() => expect(open).toHaveBeenCalledWith("https://wa.me/919000000001", "_blank", "noopener,noreferrer"));
    open.mockRestore();
  });

  it("limits assistant client cache to authorized fixture records", async () => {
    render(<App />);
    fireEvent.change(screen.getByLabelText("Role"), { target: { value: "ASSISTANT" } });
    fireEvent.click(screen.getByRole("link", { name: "Clients" }));
    expect(await screen.findByText("Demo Srinivasan Family")).toBeInTheDocument();
    expect(screen.queryByText("Demo Narayan Family")).not.toBeInTheDocument();
    expect(screen.queryByText("Create client")).not.toBeInTheDocument();
  });

  it("searches the cached client list and queues an admin archive", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "Clients" }));
    expect(await screen.findByText("Demo Narayan Family")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Search clients"), { target: { value: "Narayan" } });
    expect(screen.getByText("Demo Narayan Family")).toBeInTheDocument();
    expect(screen.queryByText("Demo Srinivasan Family")).not.toBeInTheDocument();
    fireEvent.click(screen.getByText("Queue archive"));
    expect(await screen.findByText(/Archive for Demo Narayan Family was saved locally/)).toBeInTheDocument();
  });

  it("validates and queues an admin client creation using the required phone contact", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "Clients" }));
    expect(await screen.findByText("Create client")).toBeInTheDocument();
    fireEvent.click(screen.getByText("Queue client"));
    expect(await screen.findByText("A display or family name and a usable phone are required.")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("New client display name"), { target: { value: "Demo New Family" } });
    fireEvent.change(screen.getByLabelText("New client phone"), { target: { value: "+91 90000 00009" } });
    fireEvent.click(screen.getByText("Queue client"));
    expect(await screen.findByText("Client saved locally and queued for authoritative synchronization.")).toBeInTheDocument();
  });

  it("validates and queues an admin one-time ceremony without enabling Calendar projection", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "More" }));
    expect(await screen.findByText("Create one-time ceremony")).toBeInTheDocument();
    fireEvent.click(screen.getByText("Queue ceremony"));
    expect(await screen.findByText("A client, title, local date, and local time are required.")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("New ceremony title"), { target: { value: "Demo New Ceremony" } });
    fireEvent.change(screen.getByLabelText("New ceremony date"), { target: { value: "2026-08-20" } });
    fireEvent.change(screen.getByLabelText("New ceremony time"), { target: { value: "09:30" } });
    fireEvent.change(screen.getByLabelText("New ceremony end time"), { target: { value: "10:30" } });
    fireEvent.change(screen.getByLabelText("New ceremony event type"), { target: { value: "event-type-homam" } });
    fireEvent.change(screen.getByLabelText("New ceremony maps URL"), { target: { value: "https://maps.example.test/demo-new" } });
    fireEvent.change(screen.getByLabelText("New ceremony requirements"), { target: { value: "Demo requirements" } });
    fireEvent.change(screen.getByLabelText("New ceremony assistant notes"), { target: { value: "Demo assistant note" } });
    fireEvent.change(screen.getByLabelText("New ceremony internal notes"), { target: { value: "Demo internal note" } });
    fireEvent.click(screen.getByText("Queue ceremony"));
    expect(await screen.findByText("Ceremony saved locally and queued for authoritative synchronization.")).toBeInTheDocument();
  });

  it("lets an admin add an event type to the cached catalog", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "More" }));
    expect(await screen.findByText("Event types")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("New event type name"), { target: { value: "Demo Vratham" } });
    fireEvent.change(screen.getByLabelText("New event type duration"), { target: { value: "90" } });
    fireEvent.click(screen.getByText("Queue event type"));
    expect(await screen.findByText("Event type saved locally and queued for authoritative synchronization.")).toBeInTheDocument();
  });

  it("lets an admin edit an event type catalog row", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "More" }));
    expect(await screen.findByText("Event types")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Edit event type duration event-type-homam"), { target: { value: "90" } });
    fireEvent.click(screen.getByText("Save event type"));
    expect(await screen.findByText("Event type saved locally and queued for authoritative synchronization.")).toBeInTheDocument();
  });

  it("shows admin colleague management and queues a colleague contact", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "More" }));
    expect(await screen.findByText("Colleagues")).toBeInTheDocument();
    expect(screen.getAllByText("Demo Ramesh")[0]).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Colleague phone"), { target: { value: "+91 90000 00004" } });
    fireEvent.click(screen.getByText("Queue contact"));
    expect(await screen.findByText("Contact saved locally and queued for authoritative synchronization.")).toBeInTheDocument();
  });

  it("lets an admin edit and archive a cached colleague contact", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "More" }));
    expect(await screen.findByLabelText("Edit colleague contact colleague-contact-1")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Edit colleague contact colleague-contact-1"), { target: { value: "+91 90000 00004" } });
    fireEvent.click(screen.getByText("Save contact"));
    expect(await screen.findByText("Contact change queued.")).toBeInTheDocument();
    fireEvent.click(screen.getByText("Archive contact"));
    expect(await screen.findByText("Contact archive queued.")).toBeInTheDocument();
  });

  it("lets an admin edit colleague assignment metadata", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "More" }));
    expect(await screen.findByText("Colleagues")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Edit colleague area colleague-ramesh"), { target: { value: "Demo Indiranagar" } });
    fireEvent.change(screen.getByLabelText("Edit colleague seniority colleague-ramesh"), { target: { value: "Demo senior" } });
    fireEvent.change(screen.getByLabelText("Edit colleague notes colleague-ramesh"), { target: { value: "Demo colleague note" } });
    fireEvent.click(screen.getByText("Save colleague"));
    expect(await screen.findByText("Colleague saved locally and queued for authoritative synchronization.")).toBeInTheDocument();
  });

  it("shows durable outbox status in More", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "More" }));
    expect(await screen.findByText("No pending offline changes.")).toBeInTheDocument();
  });

  it("opens an authorized cached client detail with contact information", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "Clients" }));
    expect(await screen.findByText("Demo Srinivasan Family")).toBeInTheDocument();
    fireEvent.click(screen.getAllByText("View")[0]);
    expect(await screen.findByText("Client detail · cached")).toBeInTheDocument();
    expect(screen.getByText("Contacts")).toBeInTheDocument();
    expect(screen.getByText((_, element) => element?.tagName === "P" && element.textContent?.startsWith("PHONE: +91 90000 00001 · Primary · WhatsApp"))).toBeInTheDocument();
  });

  it("shows cached important dates and queues a valid admin date", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "Clients" }));
    fireEvent.click((await screen.findAllByText("View"))[0]);
    expect(await screen.findByText("Important dates")).toBeInTheDocument();
    expect(screen.getByText("Demo anniversary · 08/15")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("New important date label"), { target: { value: "Demo renewal" } });
    fireEvent.change(screen.getByLabelText("New important date month"), { target: { value: "12" } });
    fireEvent.change(screen.getByLabelText("New important date day"), { target: { value: "31" } });
    fireEvent.click(screen.getByText("Queue important date"));
    expect(await screen.findByText("Important date saved locally and queued for authoritative synchronization.")).toBeInTheDocument();
  });

  it("lets an admin edit and archive a cached important date", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "Clients" }));
    fireEvent.click((await screen.findAllByText("View"))[0]);
    expect(await screen.findByLabelText("Edit important date label important-date-1")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Edit important date label important-date-1"), { target: { value: "Updated demo anniversary" } });
    fireEvent.change(screen.getByLabelText("Edit important date notes important-date-1"), { target: { value: "Updated demo note" } });
    fireEvent.change(screen.getByLabelText("Edit important date linked series important-date-1"), { target: { value: "series-1" } });
    fireEvent.click(screen.getByText("Save important date"));
    expect(await screen.findByText("Important date change queued.")).toBeInTheDocument();
    fireEvent.click(screen.getByText("Archive important date"));
    expect(await screen.findByText("Important date archive queued.")).toBeInTheDocument();
  });

  it("queues a validated admin client contact", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "Clients" }));
    fireEvent.click((await screen.findAllByText("View"))[0]);
    expect(await screen.findByText("Contacts")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("New client contact value"), { target: { value: "+91 90000 00009" } });
    fireEvent.click(screen.getByText("Queue contact"));
    expect(await screen.findByText("Contact saved locally and queued for authoritative synchronization.")).toBeInTheDocument();
  });

  it("queues versioned client contact edits and archives", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "Clients" }));
    fireEvent.click((await screen.findAllByText("View"))[0]);
    fireEvent.change(screen.getByLabelText("Edit client contact contact-1"), { target: { value: "+91 90000 00008" } });
    fireEvent.click(screen.getByLabelText("Edit client contact primary contact-1"));
    fireEvent.click(screen.getAllByText("Save contact")[0]);
    expect(await screen.findByText("Contact change queued.")).toBeInTheDocument();
    fireEvent.click(screen.getAllByText("Queue archive")[0]);
    expect(await screen.findByText("Contact archive queued.")).toBeInTheDocument();
  });

  it("shows admin contact archive controls but not to assistants", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "Clients" }));
    fireEvent.click((await screen.findAllByText("View"))[0]);
    expect(await screen.findAllByText("Queue archive")).not.toHaveLength(0);
    fireEvent.change(screen.getByLabelText("Role"), { target: { value: "ASSISTANT" } });
    fireEvent.click(screen.getByRole("link", { name: "Clients" }));
    fireEvent.click((await screen.findAllByText("View"))[0]);
    expect(screen.queryByText("Queue archive")).not.toBeInTheDocument();
  });

  it("lets an admin create a lightweight standalone task", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "More" }));
    expect(await screen.findByText("Create task")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("New task title"), { target: { value: "Demo follow-up" } });
    fireEvent.change(screen.getByLabelText("New task status"), { target: { value: "WAITING" } });
    fireEvent.change(screen.getByLabelText("New task waiting on"), { target: { value: "demo client confirmation" } });
    fireEvent.click(screen.getByText("Queue task"));
    expect(await screen.findByText("Task saved locally and queued for authoritative synchronization.")).toBeInTheDocument();
  });

  it("keeps assistant client details read-only", async () => {
    render(<App />);
    fireEvent.change(screen.getByLabelText("Role"), { target: { value: "ASSISTANT" } });
    fireEvent.click(screen.getByRole("link", { name: "Clients" }));
    fireEvent.click((await screen.findAllByText("View"))[0]);
    expect(await screen.findByText("Client detail · cached")).toBeInTheDocument();
    expect(screen.queryByText("Edit client")).not.toBeInTheDocument();
  });

  it("shows independent ceremony state dimensions and admin edit controls", async () => {
    render(<App />);
    fireEvent.click(screen.getByText("Today"));
    fireEvent.click((await screen.findAllByText("View"))[0]);
    expect(await screen.findByText("State breakdown")).toBeInTheDocument();
    expect(screen.getByText("Lifecycle: CONFIRMED")).toBeInTheDocument();
    expect(screen.getByText("Client confirmation: CONFIRMED")).toBeInTheDocument();
    expect(screen.getByText("Assistant coverage: CONFIRMED")).toBeInTheDocument();
    expect(screen.getByText("Readiness: READY")).toBeInTheDocument();
    expect(screen.getByText(/Last operational calculation:/)).toBeInTheDocument();
    expect(screen.getByText("Edit ceremony")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Event type ID"), { target: { value: "demo-event-type" } });
    fireEvent.change(screen.getByLabelText("Ceremony title"), { target: { value: "Updated Demo Ceremony" } });
    fireEvent.click(screen.getByText("Save ceremony changes"));
    expect(await screen.findByText("Updated Demo Ceremony")).toBeInTheDocument();
    expect(await screen.findByText("Saved locally and queued for server synchronization.")).toBeInTheDocument();
    expect(screen.getByText("Readiness: READY")).toBeInTheDocument();
  });

  it("queues explicit nulls when an admin clears optional ceremony fields", async () => {
    render(<App />);
    fireEvent.click(screen.getByText("Today"));
    fireEvent.click((await screen.findAllByText("View"))[0]);
    fireEvent.change(screen.getByLabelText("Ceremony title"), { target: { value: "Demo cleared ceremony" } });
    fireEvent.change(screen.getByLabelText("Location"), { target: { value: "" } });
    fireEvent.change(screen.getByLabelText("Maps URL"), { target: { value: "" } });
    fireEvent.change(screen.getByLabelText("Requirements"), { target: { value: "" } });
    fireEvent.change(screen.getByLabelText("Ceremony end"), { target: { value: "" } });
    fireEvent.change(screen.getByLabelText("Assistant-visible notes"), { target: { value: "" } });
    fireEvent.change(screen.getByLabelText("Internal notes"), { target: { value: "" } });
    fireEvent.click(screen.getByText("Save ceremony changes"));
    expect(await screen.findByText("Saved locally and queued for server synchronization.")).toBeInTheDocument();
    const db = new VadhiyarDatabase({ environment: "local", googleSubject: "fixture-user", datasetGeneration: "fixture" });
    await db.open();
    const queued = (await db.pendingMutations.toArray()).filter((item) => item.entityType === "events" && item.entityId === "fixture-1");
    const current = queued.reverse().find((item) => typeof item.payload === "object" && item.payload !== null && (item.payload as { title?: unknown }).title === "Demo cleared ceremony");
    expect(current?.payload).toMatchObject({ eventTypeId: null, endDateTimeUtc: null, location: null, mapsUrl: null, requirements: null, assistantVisibleNotes: null, internalNotes: null });
    await db.close();
  });

  it("shows linked tasks and operational risks on ceremony detail", async () => {
    render(<App />);
    fireEvent.click(screen.getByText("This Week"));
    const views = await screen.findAllByText("View");
    fireEvent.click(views[1]);
    expect(await screen.findByText("Tasks")).toBeInTheDocument();
    expect(screen.getByText("Confirm demo client details")).toBeInTheDocument();
    expect(screen.getByText("Operational risks")).toBeInTheDocument();
    expect(screen.getByText("Demo travel buffer requires review. Suggested action: Review the assignment schedule.")).toBeInTheDocument();
  });

  it("lets an admin queue an event archive while retaining the cached row", async () => {
    render(<App />);
    fireEvent.click(screen.getByText("Today"));
    fireEvent.click((await screen.findAllByText("View"))[0]);
    expect(await screen.findByText("State breakdown")).toBeInTheDocument();
    fireEvent.click(screen.getByText("Queue archive"));
    expect(await screen.findByText("Ceremony archive saved locally and queued for authoritative synchronization.")).toBeInTheDocument();
    expect(screen.getByText("Ganapathi Homam")).toBeInTheDocument();
  });

  it("exposes limited communication launch actions and uses launch wording", async () => {
    render(<App />);
    fireEvent.click(screen.getByText("Today"));
    fireEvent.click((await screen.findAllByText("View"))[0]);
    expect(await screen.findByText("Communication Hub")).toBeInTheDocument();
    fireEvent.click(screen.getByText("WhatsApp"));
    expect(await screen.findByText("Last whatsapp outreach launched just now")).toBeInTheDocument();
    expect(screen.getByText("Email")).toBeInTheDocument();
    fireEvent.click(screen.getByText("Email"));
    expect(await screen.findByText("Last email outreach launched just now")).toBeInTheDocument();
    expect(screen.getByText("Copy")).toBeInTheDocument();
    expect(screen.getByText("Share")).toBeInTheDocument();
    fireEvent.click(screen.getByText("Create follow-up"));
    expect(await screen.findByText("Follow-up task saved locally and queued for authoritative synchronization.")).toBeInTheDocument();
    expect(screen.queryByText(/message delivered|call answered|contacted successfully/i)).not.toBeInTheDocument();
  });

  it("keeps assistant ceremony details read-only", async () => {
    render(<App />);
    fireEvent.change(screen.getByLabelText("Role"), { target: { value: "ASSISTANT" } });
    fireEvent.click(screen.getByText("Today"));
    fireEvent.click((await screen.findAllByText("View"))[0]);
    expect(await screen.findByText("State breakdown")).toBeInTheDocument();
    expect(screen.queryByText("Edit ceremony")).not.toBeInTheDocument();
  });

  it("shows assignment state separately and lets an assistant edit only the assigned record", async () => {
    render(<App />);
    fireEvent.change(screen.getByLabelText("Role"), { target: { value: "ASSISTANT" } });
    fireEvent.click(screen.getByText("Today"));
    fireEvent.click((await screen.findAllByText("View"))[0]);
    expect(await screen.findByText("Assignments")).toBeInTheDocument();
    expect(screen.getByText("CONFIRMED · Demo fixture assignment.")).toBeInTheDocument();
    expect(screen.getByText("Save assignment")).toBeInTheDocument();
    expect(screen.getByText("Assistant coverage: CONFIRMED")).toBeInTheDocument();
    expect(screen.queryByLabelText("Assigned role assignment-1")).not.toBeInTheDocument();
  });

  it("updates cached assignment status and note immediately after an assistant mutation", async () => {
    render(<App />);
    fireEvent.change(screen.getByLabelText("Role"), { target: { value: "ASSISTANT" } });
    fireEvent.click(screen.getByText("Today"));
    fireEvent.click((await screen.findAllByText("View"))[0]);
    fireEvent.change(await screen.findByLabelText("Assignment status assignment-1"), { target: { value: "COMPLETED" } });
    fireEvent.change(screen.getByLabelText("Assistant note assignment-1"), { target: { value: "Demo completion note" } });
    fireEvent.click(screen.getByText("Save assignment"));
    expect(await screen.findByText("COMPLETED · Demo completion note")).toBeInTheDocument();
  });

  it("lets an admin edit the assigned role while preserving the assignment status editor", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "Today" }));
    fireEvent.click((await screen.findAllByText("View"))[0]);
    const role = await screen.findByLabelText("Assigned role assignment-1");
    fireEvent.change(role, { target: { value: "LEAD" } });
    fireEvent.click(screen.getByText("Save assignment"));
    expect(await screen.findByText("Saved locally; event coverage will recalculate after synchronization.")).toBeInTheDocument();
  });

  it("lets an admin queue a new assignment from ceremony detail", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "Today" }));
    fireEvent.click((await screen.findAllByText("View"))[0]);
    expect(await screen.findByText("Add assignment")).toBeInTheDocument();
    fireEvent.click(screen.getByText("Queue assignment"));
    expect(await screen.findByText("Assignment saved locally and queued for authoritative synchronization.")).toBeInTheDocument();
  });

  it("opens cached task detail and exposes only lightweight progress fields", async () => {
    render(<App />);
    fireEvent.change(screen.getByLabelText("Role"), { target: { value: "ASSISTANT" } });
    fireEvent.click(screen.getByRole("link", { name: "More" }));
    fireEvent.click(await screen.findByText("Review demo ceremony note"));
    expect(await screen.findByText("Task detail · cached")).toBeInTheDocument();
    expect(screen.getByText("Status: OPEN")).toBeInTheDocument();
    expect(screen.getByText("Update task")).toBeInTheDocument();
    expect(screen.getByLabelText("Task status")).toBeInTheDocument();
    expect(screen.queryByLabelText("Task blocking")).not.toBeInTheDocument();
    expect(screen.queryByText("Queue archive")).not.toBeInTheDocument();
    expect(screen.queryByText("Create workflow")).not.toBeInTheDocument();
  });

  it("does not queue the admin-only blocking field for assistant task progress", async () => {
    render(<App />);
    fireEvent.change(screen.getByLabelText("Role"), { target: { value: "ASSISTANT" } });
    fireEvent.click(screen.getByRole("link", { name: "More" }));
    fireEvent.click(await screen.findByText("Review demo ceremony note"));
    fireEvent.change(screen.getByLabelText("Task status"), { target: { value: "DONE" } });
    fireEvent.click(screen.getByText("Save task progress"));
    expect(await screen.findByText("Saved locally and queued for server synchronization.")).toBeInTheDocument();
  });

  it("lets an admin queue task archival while retaining cached task state", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "More" }));
    fireEvent.click(await screen.findByText("Confirm demo client details"));
    expect(await screen.findByText("Task detail · cached")).toBeInTheDocument();
    expect(screen.getByLabelText("Task blocking")).toBeInTheDocument();
    fireEvent.click(screen.getByText("Queue archive"));
    expect(await screen.findByText("Task archive saved locally and queued for authoritative synchronization.")).toBeInTheDocument();
    expect(screen.getByText("Confirm demo client details")).toBeInTheDocument();
  });

  it("shows quarantined intake only in the lead review queue", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "More" }));
    expect(await screen.findByText("Operational risks")).toBeInTheDocument();
    const risks = await screen.findAllByText((_, element) => element?.tagName === "SPAN" && element.textContent?.includes("Demo travel buffer requires review.") && element.textContent.includes("Review the assignment schedule.") || false);
    expect(risks[0]).toBeInTheDocument();
    fireEvent.click(screen.getByText("Acknowledge"));
    expect(await screen.findByText("WARNING · TIME_BUFFER · ACKNOWLEDGED")).toBeInTheDocument();
    expect(await screen.findByText("Intake review queue")).toBeInTheDocument();
    fireEvent.click(await screen.findByText("Demo Intake Family"));
    expect(await screen.findByText("Quarantined intake · cached")).toBeInTheDocument();
    expect(screen.getByText(/does not create a client or event/)).toBeInTheDocument();
    fireEvent.click(screen.getByText("Promote with mapped fields"));
    expect(await screen.findByText("A display or family name and a usable phone are required.")).toBeInTheDocument();
    fireEvent.click(screen.getByText("Mark in review"));
    expect(await screen.findByText("Saved locally and queued for review.")).toBeInTheDocument();
  });

  it("maps an update request to an explicit client follow-up task", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "More" }));
    fireEvent.click(await screen.findByText("Demo Correction Request"));
    expect(await screen.findByText("Map to follow-up task")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Create follow-up task" }));
    expect(await screen.findByText("Follow-up task saved locally and queued for authoritative validation.")).toBeInTheDocument();
  });

  it("shows the admin Calendar projection queue and queues a retry", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "More" }));
    expect(await screen.findByText("Calendar projection queue")).toBeInTheDocument();
    expect(await screen.findByText("CREATE · FAILED · event fixture-2")).toBeInTheDocument();
    fireEvent.click(screen.getByText("Retry"));
    expect(await screen.findByText("CREATE · RETRY · event fixture-2")).toBeInTheDocument();
  });

  it("surfaces recurring-series health with an explanation", async () => {
    render(<App />);
    expect(await screen.findByText("Demo Amavasya observance", { exact: false })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("link", { name: "More" }));
    expect(await screen.findByText("WARNING · Demo Amavasya observance")).toBeInTheDocument();
    expect(screen.getAllByText("Curated source coverage ends before the required horizon.", { exact: false }).length).toBeGreaterThan(0);
  });

  it("lets an admin queue a recurring series from cached setup", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "More" }));
    expect(await screen.findByText("Create recurring series")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("New series title"), { target: { value: "Demo annual observance" } });
    fireEvent.change(screen.getByLabelText("New series start date"), { target: { value: "2026-09-01" } });
    fireEvent.change(screen.getByLabelText("New series maps URL"), { target: { value: "https://maps.example.test/demo-series" } });
    fireEvent.change(screen.getByLabelText("New series requirements"), { target: { value: "Demo series requirements" } });
    fireEvent.click(screen.getByText("Queue recurring series"));
    expect(await screen.findByText("Event series saved locally and queued for authoritative synchronization.")).toBeInTheDocument();
  });

  it("queues idempotent occurrence generation for a cached series", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "More" }));
    expect(await screen.findByText("Generate occurrences")).toBeInTheDocument();
    fireEvent.click(screen.getByText("Generate occurrences"));
    expect(await screen.findByText("Occurrence generation saved locally and queued for authoritative synchronization.")).toBeInTheDocument();
  });

  it("queues an admin client edit optimistically and reports it as pending", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "Clients" }));
    fireEvent.click((await screen.findAllByText("View"))[0]);
    const input = await screen.findByLabelText("Display name");
    fireEvent.change(input, { target: { value: "Demo Updated Family" } });
    fireEvent.click(screen.getByText("Save client changes"));
    expect(await screen.findByText("Demo Updated Family")).toBeInTheDocument();
    expect(await screen.findByText("Saved locally and queued for server synchronization.")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("link", { name: "More" }));
    expect(await screen.findByText(/\d+ changes waiting to sync\./)).toBeInTheDocument();
  });

  it("shows authorization management only in the admin More surface", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "More" }));
    expect(await screen.findByText("Add authorized user")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Role"), { target: { value: "ASSISTANT" } });
    expect(screen.queryByText("Add authorized user")).not.toBeInTheDocument();
  });
});
