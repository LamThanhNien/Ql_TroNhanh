import { test, expect } from "./fixtures/index";

test.describe("Service Management", () => {
  test("landlord can view services list", async ({ landlordPage }) => {
    await landlordPage.goto("/services");
    await expect(landlordPage.getByRole("heading", { level: 1 })).toBeVisible();
    await expect(landlordPage.locator("table, [class*='card']").first()).toBeVisible({
      timeout: 10_000,
    });
  });

  test("landlord can open create service dialog", async ({ landlordPage }) => {
    await landlordPage.goto("/services");
    const addBtn = landlordPage.getByRole("button", { name: /thêm|tạo/i });
    await addBtn.click();
    await expect(landlordPage.getByRole("dialog")).toBeVisible();
  });

  test("services page shows service rows or empty state", async ({ landlordPage }) => {
    await landlordPage.goto("/services");
    await expect(landlordPage.locator("table, [class*='card']").first()).toBeVisible({ timeout: 10_000 });
  });

  test("active toggle is interactable", async ({ landlordPage }) => {
    await landlordPage.goto("/services");
    const toggle = landlordPage.locator("[role='switch']").first();
    if (await toggle.isVisible()) {
      const initial = await toggle.getAttribute("aria-checked");
      await toggle.click();
      await landlordPage.waitForTimeout(300);
      const after = await toggle.getAttribute("aria-checked");
      expect(after).not.toBe(initial);
      await toggle.click();
    }
  });
});
