import { test, expect } from "./fixtures/index";

test.describe("Tenant Portal", () => {
  test("tenant dashboard shows room info", async ({ tenantPage }) => {
    await tenantPage.goto("/tenant");
    await expect(tenantPage.locator("main")).toBeVisible();
    await expect(tenantPage.locator("[class*='card']").first()).toBeVisible({
      timeout: 10_000,
    });
  });

  test("tenant can view profile page", async ({ tenantPage }) => {
    await tenantPage.goto("/tenant/profile");
    await expect(tenantPage.getByRole("heading", { level: 1 })).toBeVisible();
  });

  test("tenant can view bills page", async ({ tenantPage }) => {
    await tenantPage.goto("/tenant/bills");
    await expect(tenantPage.getByRole("heading", { level: 1 })).toBeVisible();
  });

  test("tenant can view contracts page", async ({ tenantPage }) => {
    await tenantPage.goto("/tenant/contracts");
    await expect(tenantPage.getByRole("heading", { level: 1 })).toBeVisible();
  });

  test("tenant can view requests page", async ({ tenantPage }) => {
    await tenantPage.goto("/tenant/requests");
    await expect(tenantPage.getByRole("heading", { level: 1 })).toBeVisible();
  });

  test("tenant navigation between pages works", async ({ tenantPage }) => {
    await tenantPage.goto("/tenant");
    const billsLink = tenantPage.getByRole("link", { name: "Hóa đơn", exact: true }).first();
    if (await billsLink.isVisible()) {
      await billsLink.click();
      await tenantPage.waitForURL("**/tenant/bills**");
      await expect(tenantPage).toHaveURL(/\/tenant\/bills/);
    }
  });

  test("tenant can view their bill detail", async ({ tenantPage, dataFactory }) => {
    // Use tenant/my-bills endpoint via landlord auth to check if seed bills exist
    // The dataFactory only supports landlord/admin; we query /bills as landlord to confirm data
    const bills = await dataFactory.asLandlord<Array<{ bill_id: number }>>(
      "GET",
      "/bills?page=1&page_size=10",
    );
    test.skip(bills.length === 0, "No bills in seed");
    await tenantPage.goto("/tenant/bills");
    const billRow = tenantPage.locator("[class*='card'], tr").first();
    if (await billRow.isVisible()) {
      await billRow.click();
      await tenantPage.waitForTimeout(500);
      await expect(tenantPage.locator("main")).toBeVisible();
    }
  });

  test("tenant contract detail accessible", async ({ tenantPage }) => {
    await tenantPage.goto("/tenant/contracts");
    await expect(tenantPage.getByRole("heading", { level: 1 })).toBeVisible();
    const firstRow = tenantPage.locator("[class*='card'], tr").first();
    if (await firstRow.isVisible()) {
      await firstRow.click();
      await tenantPage.waitForTimeout(500);
      await expect(tenantPage.locator("main")).toBeVisible();
    }
  });
});
