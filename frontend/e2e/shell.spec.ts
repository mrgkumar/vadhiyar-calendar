import { expect, test } from "@playwright/test";

test("renders the required primary navigation and cached command center", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("link", { name: "Home" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Today" })).toBeVisible();
  await expect(page.getByRole("link", { name: "This Week" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Clients" })).toBeVisible();
  await expect(page.getByRole("link", { name: "More" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Command Center" })).toBeVisible();
  await expect(page.getByText("Demo Srinivasan Family")).toBeVisible();
});

test("assistant Home is assigned-first and Today uses compact field actions", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Role").selectOption("ASSISTANT");
  await expect(page.getByRole("heading", { name: "My Assigned Ceremonies", exact: true })).toBeVisible();
  await page.getByRole("link", { name: "Today" }).click();
  await expect(page.getByRole("heading", { name: "Today" })).toBeVisible();
  await expect(page.getByTestId("compact-event-row")).toHaveCount(1);
  await expect(page.getByRole("link", { name: "View" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Map" })).toBeVisible();
  await expect(page.getByRole("button", { name: "WhatsApp" })).toBeVisible();
});

test("Compact Field Mode preserves the mobile action-count contract", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/today");
  const row = page.getByTestId("compact-event-row");
  await expect(row).toHaveCount(2);
  await expect(row.first().getByRole("link", { name: "View" })).toHaveCount(1);
  await expect(row.first().getByRole("button")).toHaveCount(2);
  await expect(row.first().getByRole("button", { name: "Map" })).toHaveCount(1);
  await expect(row.first().getByRole("button", { name: "WhatsApp" })).toHaveCount(1);
});

test("Compact Field Mode opens Map and WhatsApp targets", async ({ page }) => {
  const requests: string[] = [];
  page.context().on("request", (request) => requests.push(request.url()));
  await page.goto("/today");
  await page.getByTestId("compact-event-row").first().getByRole("button", { name: "Map" }).click();
  await expect.poll(() => requests).toContain("https://maps.example.test/demo-whitefield");

  await page.getByTestId("compact-event-row").first().getByRole("button", { name: "WhatsApp" }).click();
  await expect.poll(() => requests).toContain("https://wa.me/919000000001");
});

test("assistant Clients view excludes the unauthorized demo client", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Role").selectOption("ASSISTANT");
  await page.getByRole("link", { name: "Clients" }).click();
  await expect(page.getByText("Demo Srinivasan Family")).toBeVisible();
  await expect(page.getByText("Demo Narayan Family")).toHaveCount(0);
});

test("Today renders cached data without a routine API request", async ({ page }) => {
  const apiRequests: string[] = [];
  page.on("request", (request) => {
    if (new globalThis.URL(request.url()).pathname.startsWith("/api/")) apiRequests.push(request.url());
  });
  await page.goto("/today");
  await expect(page.getByRole("heading", { name: "Today" })).toBeVisible();
  await expect(page.getByText("Demo Srinivasan Family")).toBeVisible();
  expect(apiRequests).toEqual([]);
});

test("This Week renders all current-week cached ceremonies", async ({ page }) => {
  await page.goto("/week");
  await expect(page.getByRole("heading", { name: "This Week" })).toBeVisible();
  await expect(page.getByTestId("compact-event-row")).toHaveCount(2);
});

test("primary controls expose a visible keyboard focus indicator", async ({ page }) => {
  await page.goto("/");
  const today = page.getByRole("link", { name: "Today" });
  await today.focus();
  await expect(today).toBeFocused();
  await expect.poll(() => today.evaluate((element) => globalThis.getComputedStyle(element).outlineStyle)).toBe("solid");
  await expect.poll(() => today.evaluate((element) => globalThis.getComputedStyle(element).outlineWidth)).toBe("3px");
});

test("primary routes remain refreshable and fit the mobile viewport", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  const routes = [
    ["/", "Command Center"],
    ["/today", "Today"],
    ["/week", "This Week"],
    ["/clients", "Clients"],
    ["/more", "More"],
    ["/panchangam", "Panchangam"],
  ] as const;

  for (const [route, heading] of routes) {
    await page.goto(route);
    await expect(page.getByRole("heading", { name: heading, level: 1 })).toBeVisible();
    await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)).toBe(true);
    await page.reload();
    await expect(page.getByRole("heading", { name: heading, level: 1 })).toBeVisible();
  }
});

test("offline client mutation remains in the outbox after reload", async ({ page }) => {
  await page.goto("/clients");
  await page.getByLabel("New client display name").fill("Demo Offline Family");
  await page.getByLabel("New client phone").fill("+91 90000 00009");
  await page.getByRole("button", { name: "Queue client" }).click();
  await expect(page.getByText("Client saved locally and queued for authoritative synchronization.")).toBeVisible();
  await page.getByRole("link", { name: "More" }).click();
  await expect(page.getByText("1 change waiting to sync.")).toBeVisible();
  await page.reload();
  await page.getByRole("link", { name: "More" }).click();
  await expect(page.getByText("1 change waiting to sync.")).toBeVisible();
});
