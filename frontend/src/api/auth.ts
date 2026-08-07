import { z } from "zod";
import { ROLES, type Role } from "../domain/enums";

const userSchema = z.object({
  user_id: z.string().uuid(),
  google_subject: z.string().min(1),
  email: z.string().email(),
  display_name: z.string().min(1),
  role: z.enum(ROLES),
  colleague_id: z.string().uuid().nullable(),
  authorization_version: z.number().int().positive(),
});

export interface CurrentUser {
  userId: string;
  googleSubject: string;
  email: string;
  displayName: string;
  role: Role;
  colleagueId: string | null;
  authorizationVersion: number;
}

export class AuthApiError extends Error {
  constructor(public readonly status: number, message: string) {
    super(message);
    this.name = "AuthApiError";
  }
}

type FetchLike = typeof fetch;

export class AuthClient {
  constructor(private readonly apiOrigin: string, private readonly fetcher: FetchLike = fetch) {}

  async exchange(credential: string): Promise<CurrentUser> {
    const response = await this.fetcher(this.url("/auth/exchange"), {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ credential }),
    });
    return this.readUser(response);
  }

  async me(): Promise<CurrentUser> {
    const response = await this.fetcher(this.url("/auth/me"), {
      credentials: "include",
      headers: { Accept: "application/json" },
    });
    return this.readUser(response);
  }

  async logout(): Promise<void> {
    const csrf = readCookie("vadhiyar_csrf");
    if (!csrf) throw new AuthApiError(403, "CSRF_TOKEN_MISSING");
    const response = await this.fetcher(this.url("/auth/logout"), {
      method: "POST",
      credentials: "include",
      headers: { Accept: "application/json", "X-CSRF-Token": csrf },
    });
    if (!response.ok) throw new AuthApiError(response.status, `Auth request failed: ${response.status}`);
  }

  private async readUser(response: Response): Promise<CurrentUser> {
    if (!response.ok) throw new AuthApiError(response.status, `Auth request failed: ${response.status}`);
    const user = userSchema.parse(await response.json());
    return {
      userId: user.user_id,
      googleSubject: user.google_subject,
      email: user.email,
      displayName: user.display_name,
      role: user.role,
      colleagueId: user.colleague_id,
      authorizationVersion: user.authorization_version,
    };
  }

  private url(path: string): string { return `${this.apiOrigin.replace(/\/$/, "")}/api/v1${path}`; }
}

export function createAuthClient(): AuthClient {
  const origin = import.meta.env.VITE_API_ORIGIN;
  if (!origin) throw new Error("VITE_API_ORIGIN is required for authentication");
  return new AuthClient(origin);
}

function readCookie(name: string): string | undefined {
  const prefix = `${encodeURIComponent(name)}=`;
  return document.cookie.split(";").map((item) => item.trim()).find((item) => item.startsWith(prefix))?.slice(prefix.length);
}
