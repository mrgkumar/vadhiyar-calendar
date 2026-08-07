import { describe, expect, it } from "vitest";
import { importIntake } from "./intake";

describe("intake import transport", () => {
  it("sends protected preview requests without treating them as direct Sheets access", async () => {
    document.cookie = "vadhiyar_csrf=fictional-csrf";
    let request: { method?: string; headers?: Record<string, string>; body?: unknown } | undefined;
    const result = await importIntake("https://api.example.test", "fictional-form", [{ requestType: "NEW_CLIENT" }], false, async (_url, init) => {
      request = init as { method?: string; headers?: Record<string, string>; body?: unknown };
      return new Response(JSON.stringify({ source_id: "fictional-form", preview: true, received: 1, accepted: 1, written: 0, warnings: [] }), { status: 200 });
    });
    expect(result.preview).toBe(true);
    expect(request?.method).toBe("POST");
    expect(request?.headers).toMatchObject({ "X-CSRF-Token": "fictional-csrf", "Content-Type": "application/json" });
    expect(String(request?.body)).toContain('"apply":false');
  });
});
