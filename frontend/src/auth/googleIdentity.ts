export interface GoogleCredentialResponse {
  credential: string;
}

export interface GoogleIdentityApi {
  accounts: {
    id: {
      initialize(options: { client_id: string; callback: (response: GoogleCredentialResponse) => void }): void;
      renderButton(element: object, options: { theme: string; size: string; text: string; shape: string }): void;
      cancel(): void;
    };
    oauth2: {
      initTokenClient(options: {
        client_id: string;
        scope: string;
        callback: (response: GoogleTokenResponse) => void;
      }): GoogleTokenClient;
    };
  };
}

export interface GoogleTokenResponse {
  access_token?: string;
  error?: string;
}

export interface GoogleTokenClient {
  requestAccessToken(options?: { prompt?: string }): void;
}

declare global {
  interface Window {
    google?: GoogleIdentityApi;
  }
}

const GIS_SCRIPT_SRC = "https://accounts.google.com/gsi/client";
let scriptPromise: Promise<GoogleIdentityApi> | undefined;

/** Load GIS only in the browser; no credential or secret is stored here. */
export function loadGoogleIdentity(): Promise<GoogleIdentityApi> {
  if (typeof window === "undefined" || typeof document === "undefined") return Promise.reject(new Error("GIS_BROWSER_REQUIRED"));
  if (window.google) return Promise.resolve(window.google);
  if (scriptPromise) return scriptPromise;
  scriptPromise = new Promise<GoogleIdentityApi>((resolve, reject) => {
    const existing = document.querySelector(`script[src="${GIS_SCRIPT_SRC}"]`);
    const script = existing ?? document.createElement("script");
    script.setAttribute("async", "");
    script.setAttribute("defer", "");
    script.setAttribute("src", GIS_SCRIPT_SRC);
    const finish = () => window.google ? resolve(window.google) : reject(new Error("GIS_UNAVAILABLE"));
    script.addEventListener("load", finish, { once: true });
    script.addEventListener("error", () => reject(new Error("GIS_SCRIPT_LOAD_FAILED")), { once: true });
    if (!existing) document.head.appendChild(script);
  }).catch((error) => { scriptPromise = undefined; throw error; });
  return scriptPromise;
}

export const PILOT_DRIVE_SCOPE = "https://www.googleapis.com/auth/drive.file";

export async function requestPilotDriveToken(clientId: string): Promise<string> {
  const api = await loadGoogleIdentity();
  return new Promise((resolve, reject) => {
    const tokenClient = api.accounts.oauth2.initTokenClient({
      client_id: clientId,
      scope: PILOT_DRIVE_SCOPE,
      callback: (response) => {
        if (response.access_token) resolve(response.access_token);
        else reject(new Error(response.error ?? "GOOGLE_DRIVE_TOKEN_FAILED"));
      },
    });
    tokenClient.requestAccessToken({ prompt: "consent" });
  });
}
