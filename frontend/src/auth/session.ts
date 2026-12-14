import { AuthApiError, createAuthClient, type AuthClient, type CurrentUser } from "../api/auth";

export type SessionState =
  | { status: "FIXTURE" }
  | { status: "PILOT" }
  | { status: "LOADING" }
  | { status: "AUTHENTICATED"; user: CurrentUser }
  | { status: "AUTH_REQUIRED" }
  | { status: "ERROR"; error: unknown };

export async function resolveSession(client?: AuthClient): Promise<SessionState> {
  if (!client && !import.meta.env.VITE_API_ORIGIN) return import.meta.env.VITE_ENVIRONMENT === "production" ? { status: "PILOT" } : { status: "FIXTURE" };
  try {
    const user = await (client ?? createAuthClient()).me();
    return { status: "AUTHENTICATED", user };
  } catch (error) {
    if (error instanceof AuthApiError && (error.status === 401 || error.status === 403)) return { status: "AUTH_REQUIRED" };
    return { status: "ERROR", error };
  }
}
