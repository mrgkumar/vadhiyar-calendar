/* global CustomEvent, Event */

import { expect, test } from "@playwright/test";

test("unlocked pilot projection feeds the cached Today screen", async ({ page }) => {
  await page.goto("/more");
  await page.evaluate(() => {
    window.dispatchEvent(new CustomEvent("pilot-projection-unlocked", {
      detail: {
        workspaceId: "pilot-workspace",
        recipient: "assistant@example.test",
        datasetGeneration: "pilot-generation-1",
        authorizationVersion: 1,
        events: [{ id: "pilot-event-1", title: "Pilot ceremony", client: "Pilot family", location: "Pilot area", time: "06:30", startDateTimeUtc: "2026-12-14T01:00:00.000Z", endDateTimeUtc: "2026-12-14T02:00:00.000Z", timezone: "Asia/Kolkata", lifecycleStatus: "CONFIRMED", clientConfirmationStatus: "CONFIRMED", coverageStatus: "CONFIRMED", readinessStatus: "READY", version: 1 }],
        clients: [{ id: "pilot-client-1", displayName: "Pilot family", version: 1 }],
        assignments: [], tasks: [], colleagues: [], colleagueDetails: [], eventSeries: [], clientDetails: [],
      },
    }));
  });
  await page.getByRole("link", { name: "Today" }).click();
  await expect(page.getByText("Pilot ceremony")).toBeVisible();
  await expect(page.getByText("Pilot family · Pilot area")).toBeVisible();
  await page.getByRole("link", { name: "This Week" }).click();
  await expect(page.getByText("Pilot ceremony")).toBeVisible();
  await page.evaluate(() => window.dispatchEvent(new Event("pilot-projection-locked")));
  await expect(page.getByText("No ceremonies in this cached window.")).toBeVisible();
});
