import { expect, test } from "@playwright/test";

test("pilot controls expose Picker-based projection access without publishing secrets", async ({ page }) => {
  await page.goto("/more");
  await expect(page.getByRole("heading", { name: "Private Drive pilot" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Choose projection from Drive" })).toBeVisible();
  await expect(page.locator("body")).not.toContainText("AIzaSy");
  await expect(page.locator("body")).not.toContainText("client_secret");
});
