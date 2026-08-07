import { describe, expect, it, vi } from "vitest";
import { AuthClient } from "./auth";

const user = {
  user_id: "00000000-0000-4000-8000-000000000001",
  google_subject: "fictional-google-subject",
  email: "fictional.admin@example.test",
  display_name: "Fictional Admin",
  role: "ADMIN",
  colleague_id: null,
  authorization_version: 2,
};

describe("AuthClient", () => {
  it("exchanges credentials with an include-credentials request and validates the user", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify(user), { status: 200 }));
    const result = await new AuthClient("https://api.example.test", fetcher).exchange("fictional-id-token");
    expect(result).toMatchObject({ userId: user.user_id, googleSubject: user.google_subject, role: "ADMIN", authorizationVersion: 2 });
    expect(fetcher).toHaveBeenCalledWith("https://api.example.test/api/v1/auth/exchange", expect.objectContaining({ method: "POST", credentials: "include", body: JSON.stringify({ credential: "fictional-id-token" }) }));
  });

  it("reads the browser-readable CSRF cookie for logout", async () => {
    Object.defineProperty(document, "cookie", { configurable: true, value: "vadhiyar_csrf=fictional-csrf" });
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(null, { status: 204 }));
    await new AuthClient("https://api.example.test", fetcher).logout();
    expect(fetcher).toHaveBeenCalledWith("https://api.example.test/api/v1/auth/logout", expect.objectContaining({ method: "POST", credentials: "include", headers: expect.objectContaining({ "X-CSRF-Token": "fictional-csrf" }) }));
  });

  it("fails closed when the CSRF cookie is absent or the server rejects auth", async () => {
    Object.defineProperty(document, "cookie", { configurable: true, value: "" });
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response("", { status: 401 }));
    const client = new AuthClient("https://api.example.test", fetcher);
    await expect(client.logout()).rejects.toMatchObject({ status: 403, message: "CSRF_TOKEN_MISSING" });
    await expect(client.me()).rejects.toMatchObject({ status: 401 });
  });
});
