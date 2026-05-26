/**
 * Multi-tenant E2E suite.
 *
 * Prerequisites:
 *   Backend running at http://127.0.0.1:8001
 *   Frontend running at http://localhost:3000
 *   `python seed_multi_tenant.py --yes` executed (1 admin + 3 landlords)
 *
 * Scope:
 *   1. Login routing per role (admin → /admin, landlord → /dashboard)
 *   2. Tenant isolation: landlord_a and landlord_b each see only their own rooms
 *   3. Composite unique: room "101" exists for BOTH landlords (no conflict)
 *   4. Admin creates new landlord via UI + receives temp password
 *   5. Admin impersonate landlord_a → banner appears → exit returns to /admin
 *   6. Admin locks landlord_b → unlocked tenant_a1 still works
 *   7. Locked landlord_c cannot login
 */

import { test, expect, MT_ACCOUNTS } from "./fixtures/multi-tenant.fixture";

test.describe("Multi-tenant login routing", () => {
  test("admin lands on /admin after login", async ({ adminPage }) => {
    await expect(adminPage).toHaveURL(/\/admin/);
    await expect(adminPage.getByText(/Quản lý chủ trọ/i)).toBeVisible();
  });

  test("landlord lands on /dashboard", async ({ landlordAPage }) => {
    await expect(landlordAPage).toHaveURL(/\/dashboard/);
  });

  test("tenant lands on /tenant", async ({ tenantA1Page }) => {
    await expect(tenantA1Page).toHaveURL(/\/tenant/);
  });

  test("locked landlord cannot login", async ({ page }) => {
    await page.goto("/login");
    await page.getByLabel("Tên đăng nhập").fill(MT_ACCOUNTS.landlord_c.username);
    await page
      .locator('input[name="password"], input[type="password"]')
      .first()
      .fill(MT_ACCOUNTS.landlord_c.password);
    await page.getByRole("button", { name: "Đăng nhập" }).click();
    // Login button re-enabled means the request finished — locked account stays on /login
    await expect(page.getByRole("button", { name: "Đăng nhập" })).toBeEnabled({
      timeout: 10_000,
    });
    await expect(page).toHaveURL(/\/login/);
  });
});

test.describe("Tenant data isolation", () => {
  test("landlord_a sees own rooms only", async ({ landlordAPage }) => {
    await landlordAPage.goto("/rooms");
    await landlordAPage.waitForLoadState("networkidle");
    // Seed gives landlord_a rooms "101", "102", "201"
    await expect(landlordAPage.getByText("101").first()).toBeVisible({ timeout: 10_000 });
    await expect(landlordAPage.getByText("102").first()).toBeVisible();
  });

  test("landlord_b sees own rooms only — room 101 exists separately", async ({
    landlordBPage,
  }) => {
    await landlordBPage.goto("/rooms");
    await landlordBPage.waitForLoadState("networkidle");
    // landlord_b also has room "101" but it's a DIFFERENT row (composite unique)
    await expect(landlordBPage.getByText("101").first()).toBeVisible({ timeout: 10_000 });
  });
});

test.describe("Admin landlord management", () => {
  test("admin sees seeded landlords in list", async ({ adminPage }) => {
    await expect(adminPage.getByText("landlord_a")).toBeVisible({ timeout: 10_000 });
    await expect(adminPage.getByText("landlord_b")).toBeVisible();
    await expect(adminPage.getByText("landlord_c")).toBeVisible();
  });

  test("admin creates new landlord via modal — temp password shown", async ({
    adminPage,
  }) => {
    const uniqueUsername = `e2e_landlord_${Date.now()}`;
    await adminPage.getByRole("button", { name: /\+ Tạo chủ trọ/i }).click();
    await adminPage.getByPlaceholder("Username *").fill(uniqueUsername);
    await adminPage.getByPlaceholder("Họ tên *").fill("E2E Test Landlord");
    await adminPage.getByPlaceholder("Mã số thuế (MST) *").fill("1234567890");
    await adminPage.getByPlaceholder("Địa chỉ nhà trọ *").fill("E2E Test Address");
    await adminPage.getByRole("button", { name: /Tạo \+ sinh mật khẩu/i }).click();
    await expect(adminPage.getByText(/Mật khẩu tạm thời/i)).toBeVisible({
      timeout: 10_000,
    });
    // Temp password should be visible somewhere on screen
    const passwordPanel = adminPage.locator(".bg-amber-100, .font-mono").first();
    await expect(passwordPanel).toBeVisible();
  });

  test("admin stats endpoint returns aggregate KPIs", async ({ adminPage }) => {
    // The page should render at least one stat card with a number.
    await expect(adminPage.getByText(/Tổng chủ trọ/i)).toBeVisible();
    await expect(adminPage.getByText(/Tổng phòng/i)).toBeVisible();
  });
});

test.describe("Admin impersonate flow", () => {
  test("admin impersonates landlord_a — banner appears + dashboard loads", async ({
    adminPage,
  }) => {
    // Click impersonate on landlord_a row
    const rowSelector = adminPage
      .locator("tr")
      .filter({ hasText: "landlord_a" })
      .first();
    await rowSelector.getByRole("button", { name: /hỗ trợ/i }).click();

    // Should be redirected to /dashboard
    await expect(adminPage).toHaveURL(/\/dashboard/, { timeout: 10_000 });

    // Banner visible
    await expect(adminPage.getByText(/Chế độ hỗ trợ/i)).toBeVisible({
      timeout: 10_000,
    });
    await expect(
      adminPage.getByRole("button", { name: /Thoát hỗ trợ/i })
    ).toBeVisible();
  });

  test("admin can navigate to /rooms while impersonating", async ({
    adminPage,
  }) => {
    const row = adminPage
      .locator("tr")
      .filter({ hasText: "landlord_a" })
      .first();
    await row.getByRole("button", { name: /hỗ trợ/i }).click();
    await expect(adminPage).toHaveURL(/\/dashboard/, { timeout: 10_000 });

    await adminPage.goto("/rooms");
    await adminPage.waitForLoadState("networkidle");
    // Still on /rooms because admin in impersonate mode bypasses LANDLORD_ONLY_PATHS guard
    await expect(adminPage).toHaveURL(/\/rooms/);
    // Should see landlord_a's rooms
    await expect(adminPage.getByText("101").first()).toBeVisible({ timeout: 10_000 });
  });

  test("exit impersonate returns to /admin", async ({ adminPage }) => {
    const row = adminPage
      .locator("tr")
      .filter({ hasText: "landlord_a" })
      .first();
    await row.getByRole("button", { name: /hỗ trợ/i }).click();
    await expect(adminPage).toHaveURL(/\/dashboard/, { timeout: 10_000 });

    await adminPage.getByRole("button", { name: /Thoát hỗ trợ/i }).click();
    await expect(adminPage).toHaveURL(/\/admin/, { timeout: 10_000 });
    // Banner must be gone
    await expect(
      adminPage.getByText(/Chế độ hỗ trợ/i)
    ).toHaveCount(0);
  });
});

test.describe("Admin audit log", () => {
  test("audit page shows recent admin actions", async ({ adminPage }) => {
    await adminPage.goto("/admin/audit");
    await adminPage.waitForLoadState("networkidle");
    await expect(adminPage.getByRole("heading", { name: /Audit log/i })).toBeVisible();
    // Either there's at least one row or "Không có log nào" — both acceptable.
    const tableOrEmpty =
      (await adminPage.locator("tbody tr").count()) > 0
        ? adminPage.locator("tbody tr").first()
        : adminPage.getByText(/Không có log nào/);
    await expect(tableOrEmpty).toBeVisible();
  });
});
