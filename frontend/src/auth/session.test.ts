import { describe, expect, it, vi } from "vitest";
import { AuthApiError, type AuthClient, type CurrentUser } from "../api/auth";
import { resolveSession } from "./session";

const user: CurrentUser = {
  userId: "00000000-0000-4000-8000-000000000001", googleSubject: "demo-google-subject",
  email: "demo@example.test", displayName: "Demo User", role: "ASSISTANT",
  colleagueId: null, authorizationVersion: 1,
};

describe("resolveSession", () => {
  it("uses explicit fixture mode when no API origin is configured", async () => {
    expect((await resolveSession()).status).toBe("FIXTURE");
  });

  it("uses browser-only pilot mode for a production static build without an API", async () => {
    vi.stubEnv("VITE_ENVIRONMENT", "production");
    vi.stubEnv("VITE_API_ORIGIN", "");
    await expect(resolveSession()).resolves.toEqual({ status: "PILOT" });
    vi.unstubAllEnvs();
  });

  it("returns the authenticated principal without allowing the caller to choose its role", async () => {
    const client = { me: vi.fn(async () => user) } as unknown as AuthClient;
    await expect(resolveSession(client)).resolves.toMatchObject({ status: "AUTHENTICATED", user: { role: "ASSISTANT", googleSubject: user.googleSubject } });
  });

  it("turns an unauthenticated server response into a fail-closed state", async () => {
    const client = { me: vi.fn(async () => { throw new AuthApiError(401, "AUTH_REQUIRED"); }) } as unknown as AuthClient;
    await expect(resolveSession(client)).resolves.toEqual({ status: "AUTH_REQUIRED" });
  });
});
