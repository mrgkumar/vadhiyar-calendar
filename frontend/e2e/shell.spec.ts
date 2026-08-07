import { expect, test } from "@playwright/test";

test("renders the required primary navigation and cached command center", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("link", { name: "Home" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Today" })).toBeVisible();
  await expect(page.getByRole("link", { name: "This Week" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Clients" })).toBeVisible();
  await expect(page.getByRole("link", { name: "More" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Command Center" })).toBeVisible();
  await expect(page.getByText("Fictional Srinivasan Family")).toBeVisible();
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

test("assistant Clients view excludes the unauthorized fictional client", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Role").selectOption("ASSISTANT");
  await page.getByRole("link", { name: "Clients" }).click();
  await expect(page.getByText("Fictional Srinivasan Family")).toBeVisible();
  await expect(page.getByText("Fictional Narayan Family")).toHaveCount(0);
});

test("Today renders cached data without a routine API request", async ({ page }) => {
  const apiRequests: string[] = [];
  page.on("request", (request) => {
    if (new globalThis.URL(request.url()).pathname.startsWith("/api/")) apiRequests.push(request.url());
  });
  await page.goto("/today");
  await expect(page.getByRole("heading", { name: "Today" })).toBeVisible();
  await expect(page.getByText("Fictional Srinivasan Family")).toBeVisible();
  expect(apiRequests).toEqual([]);
});
