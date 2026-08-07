import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import App from "./App";

describe("foundation shell", () => { it("renders primary navigation", async () => { render(<App />); expect(screen.getByText("Home")).toBeInTheDocument(); expect(await screen.findByText("Command Center")).toBeInTheDocument(); }); });
