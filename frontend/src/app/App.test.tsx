import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import App from "./App";

describe("foundation shell", () => { it("renders primary navigation", async () => { render(<App />); expect(screen.getByText("Home")).toBeInTheDocument(); expect(await screen.findByText("Command Center")).toBeInTheDocument(); }); });

describe("cache-first role views", () => {
  it("shows assistant assigned-first home and compact field actions", async () => {
    render(<App />);
    fireEvent.change(screen.getByLabelText("Role"), { target: { value: "ASSISTANT" } });
    expect(await screen.findByText("My Assigned Ceremonies")).toBeInTheDocument();
    expect((await screen.findAllByTestId("compact-event-row"))[0]).toBeInTheDocument();
    expect(screen.getByText("View")).toBeInTheDocument();
    expect(screen.getByText("Map")).toBeInTheDocument();
    expect(screen.getByText("WhatsApp")).toBeInTheDocument();
  });

  it("limits assistant client cache to authorized fixture records", async () => {
    render(<App />);
    fireEvent.change(screen.getByLabelText("Role"), { target: { value: "ASSISTANT" } });
    fireEvent.click(screen.getByText("Clients"));
    expect(await screen.findByText("Fictional Srinivasan Family")).toBeInTheDocument();
    expect(screen.queryByText("Fictional Narayan Family")).not.toBeInTheDocument();
  });

  it("shows durable outbox status in More", async () => {
    render(<App />);
    fireEvent.click(screen.getByText("More"));
    expect(await screen.findByText("No pending offline changes.")).toBeInTheDocument();
  });

  it("opens an authorized cached client detail with contact information", async () => {
    render(<App />);
    fireEvent.click(screen.getByText("Clients"));
    expect(await screen.findByText("Fictional Srinivasan Family")).toBeInTheDocument();
    fireEvent.click(screen.getAllByText("View")[0]);
    expect(await screen.findByText("Client detail · cached")).toBeInTheDocument();
    expect(screen.getByText("Contacts")).toBeInTheDocument();
    expect(screen.getByText((_, element) => element?.textContent === "PHONE: +91 90000 00001 · Primary · WhatsApp")).toBeInTheDocument();
  });
});
