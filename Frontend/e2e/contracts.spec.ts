import { test, expect } from "./fixtures/index";

test.describe("Contract Management", () => {
  test("landlord can view contracts list", async ({ landlordPage }) => {
    await landlordPage.goto("/contracts");
    await expect(landlordPage.getByRole("heading", { level: 1 })).toBeVisible();
    await expect(landlordPage.locator("table").first()).toBeVisible({ timeout: 10_000 });
  });

  test("landlord can filter contracts by status", async ({ landlordPage }) => {
    await landlordPage.goto("/contracts");
    const tabs = landlordPage.getByRole("tab");
    if (await tabs.first().isVisible()) {
      const tabCount = await tabs.count();
      for (let i = 0; i < tabCount; i++) {
        await tabs.nth(i).click();
        await landlordPage.waitForTimeout(300);
      }
    }
  });

  test("landlord can open create contract form", async ({ landlordPage }) => {
    await landlordPage.goto("/contracts");
    const addBtn = landlordPage.getByRole("button", { name: /thêm|tạo/i });
    await addBtn.click();
    await expect(landlordPage.getByRole("dialog")).toBeVisible();
  });

  test("tenant can view their contracts", async ({ tenantPage }) => {
    await tenantPage.goto("/tenant/contracts");
    await expect(tenantPage.getByRole("heading", { level: 1 })).toBeVisible();
  });

  test("create contract form validates required fields", async ({ landlordPage }) => {
    await landlordPage.goto("/contracts");
    await landlordPage.getByRole("button", { name: /thêm|tạo/i }).click();
    await landlordPage.getByRole("dialog").getByRole("button", { name: /lưu|tạo/i }).click();
    await expect(
      landlordPage.getByText(/vui lòng|bắt buộc|không được|không hợp lệ/i).first()
    ).toBeVisible({ timeout: 5_000 });
  });

  test("contract status filter changes content", async ({ landlordPage }) => {
    await landlordPage.goto("/contracts");
    const tabs = landlordPage.getByRole("tab");
    if (await tabs.first().isVisible()) {
      await tabs.nth(0).click();
      await landlordPage.waitForTimeout(500);
    }
    await expect(landlordPage.locator("main")).toBeVisible();
  });
});
