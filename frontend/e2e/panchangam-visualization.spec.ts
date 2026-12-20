import { expect, test } from "@playwright/test";

test("Panchangam Kāla Cakra keeps the normalized month and season without mobile overflow", async ({ page }) => {
  for (const width of [320, 390, 430, 1440]) {
    await page.setViewportSize({ width, height: 1000 });
    await page.goto("/panchangam");
    await page.getByRole("tab", { name: /கால சக்கரம்|Kāla Cakra/ }).click();

    await expect(page.getByText("மார்கழி", { exact: true }).first()).toBeVisible();
    await expect(page.getByText("ஹேமந்தம்", { exact: true }).first()).toBeVisible();
    await expect(page.locator("body")).toContainText("தனுர்-மாஸே");
    await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)).toBe(true);
  }
});
