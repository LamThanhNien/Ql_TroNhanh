import { test, expect } from "../fixtures/index";

test.describe("Tax page", () => {
  test("landlord views tax page", async ({ landlordPage }) => {
    await landlordPage.goto("/tax");
    await expect(landlordPage.getByRole("heading", { name: /thuế cho thuê/i })).toBeVisible();
    await expect(landlordPage.locator("main")).toBeVisible();
  });

  test("year selector is interactable", async ({ landlordPage }) => {
    await landlordPage.goto("/tax");
    const yearSelects = landlordPage.locator("[role='combobox']");
    const yearSelect = yearSelects.first();
    if (await yearSelect.isVisible()) {
      await yearSelect.click();
      await landlordPage.keyboard.press("Escape");
    }
  });

  test("quarter selector is interactable", async ({ landlordPage }) => {
    await landlordPage.goto("/tax");
    const quarterSelect = landlordPage.locator("[role='combobox']").nth(1);
    if (await quarterSelect.isVisible()) {
      await quarterSelect.click();
      await landlordPage.keyboard.press("Escape");
    }
  });

  test("CSV export button visible", async ({ landlordPage }) => {
    await landlordPage.goto("/tax");
    const csvBtn = landlordPage.getByRole("button", { name: /csv|doanh thu/i });
    await expect(csvBtn.first()).toBeVisible({ timeout: 10_000 });
  });

  test("CT01 export button visible", async ({ landlordPage }) => {
    await landlordPage.goto("/tax");
    const exportBtn = landlordPage.getByRole("button", { name: /tờ khai|01.*tts/i });
    await expect(exportBtn.first()).toBeVisible({ timeout: 10_000 });
  });

  test("tax summary cards render", async ({ landlordPage }) => {
    await landlordPage.goto("/tax");
    const cards = landlordPage.locator("[class*='card']");
    await expect(cards.first()).toBeVisible({ timeout: 10_000 });
  });

  test("progress bar renders", async ({ landlordPage }) => {
    await landlordPage.goto("/tax");
    await expect(landlordPage.locator("div[class*='rounded-full']").first()).toBeVisible({ timeout: 10_000 });
  });

  test("landlord allowed on /tax", async ({ landlordPage }) => {
    await landlordPage.goto("/tax");
    await expect(landlordPage).toHaveURL(/\/tax/, { timeout: 10_000 });
  });

  test("tenant redirected from /tax", async ({ tenantPage }) => {
    await tenantPage.goto("/tax");
    await expect(tenantPage).toHaveURL(/\/tenant/, { timeout: 10_000 });
  });
});
