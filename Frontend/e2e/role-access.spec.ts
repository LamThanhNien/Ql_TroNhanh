import { test, expect } from "./fixtures/index";

test.describe("Role-based access control", () => {
  test("admin cannot access landlord-only pages", async ({ adminPage }) => {
    await adminPage.goto("/rooms");
    await expect(adminPage).toHaveURL(/\/dashboard/, { timeout: 10_000 });
  });

  test("landlord cannot access admin-only pages", async ({ landlordPage }) => {
    await landlordPage.goto("/accounts");
    await expect(landlordPage).toHaveURL(/\/dashboard/, { timeout: 10_000 });

    await landlordPage.goto("/logs");
    await expect(landlordPage).toHaveURL(/\/dashboard/, { timeout: 10_000 });
  });

  test("tenant is redirected from dashboard to tenant portal", async ({ tenantPage }) => {
    await tenantPage.goto("/dashboard");
    await expect(tenantPage).toHaveURL(/\/tenant/, { timeout: 10_000 });
  });

  test("landlord can access rooms page", async ({ landlordPage }) => {
    await landlordPage.goto("/rooms");
    await expect(landlordPage).toHaveURL(/\/rooms/);
  });

  test("landlord can access bills page", async ({ landlordPage }) => {
    await landlordPage.goto("/bills");
    await expect(landlordPage).toHaveURL(/\/bills/);
  });

  test("landlord can access contracts page", async ({ landlordPage }) => {
    await landlordPage.goto("/contracts");
    await expect(landlordPage).toHaveURL(/\/contracts/);
  });

  test("landlord cannot access /tenant/* pages", async ({ landlordPage }) => {
    await landlordPage.goto("/tenant/bills");
    await expect(landlordPage).toHaveURL(/\/dashboard/, { timeout: 10_000 });
  });

  test("admin cannot access /tenant/* pages", async ({ adminPage }) => {
    await adminPage.goto("/tenant");
    await expect(adminPage).toHaveURL(/\/dashboard/, { timeout: 10_000 });
  });

  test("tenant cannot access /accounts", async ({ tenantPage }) => {
    await tenantPage.goto("/accounts");
    await expect(tenantPage).toHaveURL(/\/tenant/, { timeout: 10_000 });
  });

  test("tenant cannot access /tax", async ({ tenantPage }) => {
    await tenantPage.goto("/tax");
    await expect(tenantPage).toHaveURL(/\/tenant/, { timeout: 10_000 });
  });
});
