import { test, expect } from "./fixtures/index";

test.describe("System Config", () => {
  test("admin can view config page", async ({ adminPage }) => {
    await adminPage.goto("/config");
    await expect(adminPage.getByRole("heading", { level: 1 })).toBeVisible();
    await expect(adminPage.locator("form").first()).toBeVisible({ timeout: 10_000 });
  });

  test("landlord is redirected from config page", async ({ landlordPage }) => {
    await landlordPage.goto("/config");
    await landlordPage.waitForURL("**/dashboard**");
    await expect(landlordPage).toHaveURL(/\/dashboard/);
  });

  test("save with invalid data shows validation", async ({ adminPage }) => {
    await adminPage.goto("/config");
    const saveBtn = adminPage.getByRole("button", { name: /lưu|cập nhật/i }).first();
    if (await saveBtn.isVisible()) {
      const numInput = adminPage.locator("input[type='number']").first();
      if (await numInput.isVisible()) {
        await numInput.fill("-9999999");
        await saveBtn.click();
        await expect(
          adminPage.getByText(/vui lòng|không hợp lệ|lớn hơn|nhỏ hơn/i).first()
        ).toBeVisible({ timeout: 5_000 });
      }
    }
  });

  test("save success shows toast", async ({ adminPage }) => {
    await adminPage.goto("/config");
    const saveBtn = adminPage.getByRole("button", { name: /lưu|cập nhật/i }).first();
    if (await saveBtn.isVisible()) {
      await saveBtn.click();
      const status = adminPage.locator("[role='status'], [class*='toast']").first();
      await expect(status).toBeVisible({ timeout: 5_000 });
    }
  });
});
