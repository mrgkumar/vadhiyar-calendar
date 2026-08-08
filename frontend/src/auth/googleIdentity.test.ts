import { describe, expect, it } from "vitest";
import { loadGoogleIdentity } from "./googleIdentity";

describe("GIS browser seam", () => {
  it("uses an already-loaded GIS client without handling credentials in the browser", async () => {
    const api = {
      accounts: { id: { initialize: () => undefined, renderButton: () => undefined, cancel: () => undefined } },
    };
    window.google = api;
    await expect(loadGoogleIdentity()).resolves.toBe(api);
    delete window.google;
  });
});
