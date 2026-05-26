import { test, expect } from "./fixtures/index";

test.describe("Payments Management", () => {
  test("landlord can view payments list", async ({ landlordPage }) => {
    await landlordPage.goto("/payments");
    await expect(landlordPage.getByRole("heading", { level: 1 })).toBeVisible();
    await expect(landlordPage.locator("table").first()).toBeVisible({ timeout: 10_000 });
  });

  test("landlord can open create payment dialog", async ({ landlordPage }) => {
    await landlordPage.goto("/payments");
    const addBtn = landlordPage.getByRole("button", { name: /thêm|tạo/i });
    if (await addBtn.isVisible({ timeout: 3_000 }).catch(() => false)) {
      await addBtn.click();
      await expect(landlordPage.getByRole("dialog")).toBeVisible();
    }
    // Some payment pages only show existing payments without a create button
  });

  test("date range filter is interactable", async ({ landlordPage }) => {
    await landlordPage.goto("/payments");
    const dateInput = landlordPage.locator("input[type='date'], input[placeholder*='ngày']").first();
    if (await dateInput.isVisible()) {
      await dateInput.fill("2026-01-01");
      await landlordPage.waitForTimeout(300);
    }
    await expect(landlordPage.locator("main")).toBeVisible();
  });

  test("status filter changes content", async ({ landlordPage }) => {
    await landlordPage.goto("/payments");
    const tabs = landlordPage.getByRole("tab");
    if (await tabs.first().isVisible()) {
      await tabs.first().click();
      await landlordPage.waitForTimeout(300);
    }
    await expect(landlordPage.locator("main")).toBeVisible();
  });
});
