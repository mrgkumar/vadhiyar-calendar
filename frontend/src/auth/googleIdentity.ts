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
  };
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
