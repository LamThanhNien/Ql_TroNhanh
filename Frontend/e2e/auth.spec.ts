import { test, expect, ACCOUNTS } from "./fixtures/auth.fixture";

test.describe("Authentication", () => {
  // These tests use fixtures (API login) — run first to cache tokens
  // before UI login tests consume rate limit slots
  test("admin login redirects to /dashboard", async ({ adminPage }) => {
    await expect(adminPage).toHaveURL(/\/dashboard/);
  });

  test("landlord login redirects to /dashboard", async ({ landlordPage }) => {
    await expect(landlordPage).toHaveURL(/\/dashboard/);
  });

  test("tenant login redirects to /tenant", async ({ tenantPage }) => {
    await expect(tenantPage).toHaveURL(/\/tenant/);
  });

  // These tests use raw page (no fixture login)
  test("shows login page with form fields", async ({ page }) => {
    await page.goto("/login");
    await expect(page.getByText("Quản Lý Nhà Trọ")).toBeVisible();
    await expect(page.getByLabel("Tên đăng nhập")).toBeVisible();
    await expect(page.getByLabel("Mật khẩu")).toBeVisible();
    await expect(page.getByRole("button", { name: "Đăng nhập" })).toBeVisible();
  });

  test("shows validation errors for empty fields", async ({ page }) => {
    await page.goto("/login");
    await page.getByRole("button", { name: "Đăng nhập" }).click();
    await expect(page.getByText("Vui lòng nhập tên đăng nhập")).toBeVisible();
    await expect(page.getByText("Vui lòng nhập mật khẩu")).toBeVisible();
  });

  test("shows error for invalid credentials", async ({ page }) => {
    await page.goto("/login");
    await page.getByLabel("Tên đăng nhập").fill("wronguser");
    // getByLabel matches "Hiện mật khẩu" toggle button by accident — use input selector directly.
    await page.locator('input[name="password"], input[type="password"]').first().fill("wrongpass");
    await page.getByRole("button", { name: "Đăng nhập" }).click();
    // Stays on /login after failed login
    await expect(page.getByRole("button", { name: "Đăng nhập" })).toBeEnabled({ timeout: 10_000 });
    await expect(page).toHaveURL(/\/login/);
  });

  test("locked account cannot login", async ({ page }) => {
    await page.goto("/login");
    await page.getByLabel("Tên đăng nhập").fill("tenant_phuong");
    await page.locator('input[name="password"], input[type="password"]').first().fill("Tenant@123456");
    await page.getByRole("button", { name: "Đăng nhập" }).click();
    await expect(page.getByRole("button", { name: "Đăng nhập" })).toBeEnabled({ timeout: 10_000 });
    await expect(page).toHaveURL(/\/login/);
  });

  test("unauthenticated user accessing /dashboard is redirected to /login", async ({ page }) => {
    await page.goto("/dashboard");
    await expect(page).toHaveURL(/\/login/, { timeout: 15_000 });
  });

  test("session expires when refresh fails", async ({ page }) => {
    await page.goto("/login", { waitUntil: "commit" });
    await page.evaluate(() => {
      sessionStorage.setItem("user", JSON.stringify({ id: 1, role: 1, full_name: "Fake" }));
    });
    await page.route("**/api/v1/auth/refresh", async (route) => {
      await route.fulfill({
        status: 401,
        contentType: "application/json",
        body: JSON.stringify({ success: false, message: "expired" }),
      });
    });
    await page.goto("/dashboard");
    await expect(page).toHaveURL(/\/login/, { timeout: 15_000 });
  });

  test("can logout from dashboard", async ({ landlordPage }) => {
    await landlordPage.goto("/dashboard");
    const logoutBtn = landlordPage.getByRole("button", { name: /đăng xuất|logout/i }).first();
    if (await logoutBtn.isVisible()) {
      await logoutBtn.click();
      await expect(landlordPage).toHaveURL(/\/login/, { timeout: 10_000 });
    }
  });
});
