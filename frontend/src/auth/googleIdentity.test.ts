import { describe, expect, it, vi } from "vitest";
import { loadGoogleIdentity } from "./googleIdentity";

describe("GIS browser seam", () => {
  it("uses an already-loaded GIS client without handling credentials in the browser", async () => {
    const api = {
      accounts: {
        id: { initialize: () => undefined, renderButton: () => undefined, cancel: () => undefined },
        oauth2: { initTokenClient: () => ({ requestAccessToken: () => undefined }) },
      },
    };
    window.google = api;
    await expect(loadGoogleIdentity()).resolves.toBe(api);
    delete window.google;
  });

  it("requests a narrow Drive token through GIS OAuth", async () => {
    const requestAccessToken = vi.fn();
    const api = {
      accounts: {
        id: { initialize: () => undefined, renderButton: () => undefined, cancel: () => undefined },
        oauth2: {
          initTokenClient: vi.fn(({ callback }) => {
            requestAccessToken.mockImplementation(() => callback({ access_token: "fictional-token" }));
            return { requestAccessToken };
          }),
        },
      },
    };
    window.google = api;
    await expect((await import("./googleIdentity")).requestPilotDriveToken("fictional-client-id")).resolves.toBe("fictional-token");
    expect(api.accounts.oauth2.initTokenClient).toHaveBeenCalledWith(expect.objectContaining({
      client_id: "fictional-client-id",
      scope: "https://www.googleapis.com/auth/drive.file",
    }));
    delete window.google;
  });
});
