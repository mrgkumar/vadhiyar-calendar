import { expect, test } from "@playwright/test";

test.describe("More control centre", () => {
  for (const width of [320, 360, 390, 768, 1024, 1440]) {
    test(`keeps the control centre usable at ${width}px`, async ({ page }) => {
      await page.setViewportSize({ width, height: 1000 });
      await page.goto("/more");
      await expect(page.getByRole("heading", { name: "More", level: 1 })).toBeVisible();
      await expect(page.getByRole("heading", { name: "Daily tools" })).toBeVisible();
      await expect(page.getByRole("heading", { name: "Workspace connection" })).toBeVisible();
      await expect(page.getByRole("link", { name: /Panchangam.*Vakya daily reference/ })).toHaveAttribute("href", "/panchangam");
      await expect(page.getByTestId("panchangam-overview")).toHaveCount(0);
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    });
  }
});
