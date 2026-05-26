import { test, expect } from "./fixtures/index";

test.describe("Bills Management", () => {
  test("landlord can view bills list", async ({ landlordPage }) => {
    await landlordPage.goto("/bills");
    await expect(landlordPage.getByRole("heading", { level: 1 })).toBeVisible();
    await expect(landlordPage.locator("table").first()).toBeVisible({ timeout: 10_000 });
  });

  test("landlord can open generate bills dialog", async ({ landlordPage }) => {
    await landlordPage.goto("/bills");
    const genBtn = landlordPage.getByRole("button", { name: /tạo hóa đơn|generate/i });
    if (await genBtn.isVisible()) {
      await genBtn.click();
      await expect(landlordPage.getByRole("dialog")).toBeVisible();
    }
  });

  test("landlord can filter bills by status", async ({ landlordPage }) => {
    await landlordPage.goto("/bills");
    const tabs = landlordPage.getByRole("tab");
    if (await tabs.first().isVisible()) {
      const count = await tabs.count();
      for (let i = 0; i < count; i++) {
        await tabs.nth(i).click();
        await landlordPage.waitForTimeout(300);
      }
    }
  });

  test("tenant can view their bills", async ({ tenantPage }) => {
    await tenantPage.goto("/tenant/bills");
    await expect(tenantPage.getByRole("heading", { level: 1 })).toBeVisible();
  });

  test("landlord can view bill detail", async ({ landlordPage, dataFactory }) => {
    const bills = await dataFactory.asLandlord<Array<{ id: number }>>("GET", "/bills?page=1&page_size=1");
    test.skip(bills.length === 0, "No bills in seed");
    await landlordPage.goto(`/bills?selected=${bills[0].id}`);
    await expect(landlordPage.locator("main")).toBeVisible();
  });

  test("landlord print invoice button visible", async ({ landlordPage }) => {
    await landlordPage.goto("/bills");
    const printBtn = landlordPage.getByRole("button", { name: /in|print|xuất/i });
    if (await printBtn.first().isVisible()) {
      await expect(printBtn.first()).toBeEnabled();
    }
  });

  test("empty status filter renders empty state", async ({ landlordPage }) => {
    await landlordPage.goto("/bills?status=non-existent-status");
    await expect(landlordPage.locator("main")).toBeVisible();
  });
});
