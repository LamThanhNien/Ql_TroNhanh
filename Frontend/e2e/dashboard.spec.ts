import { test, expect } from "./fixtures/index";

test.describe("Dashboard", () => {
  test("landlord dashboard loads with summary cards", async ({ landlordPage }) => {
    await landlordPage.goto("/dashboard");
    await expect(landlordPage.locator("main")).toBeVisible();
    const cards = landlordPage.locator("[class*='card']");
    await expect(cards.first()).toBeVisible({ timeout: 10_000 });
  });

  test("landlord dashboard renders charts", async ({ landlordPage }) => {
    await landlordPage.goto("/dashboard");
    await expect(landlordPage.locator("svg.recharts-surface").first()).toBeVisible({
      timeout: 15_000,
    });
  });

  test("admin dashboard loads", async ({ adminPage }) => {
    await adminPage.goto("/dashboard");
    await expect(adminPage.locator("main")).toBeVisible();
  });

  test("admin dashboard shows distinct admin metrics", async ({ adminPage }) => {
    await adminPage.goto("/dashboard");
    const adminMetric = adminPage.getByText(/tài khoản|người dùng|user/i).first();
    await expect(adminMetric).toBeVisible({ timeout: 10_000 });
  });

  test("landlord dashboard shows revenue metric", async ({ landlordPage }) => {
    await landlordPage.goto("/dashboard");
    const revenueMetric = landlordPage.getByText(/doanh thu|thu nhập|revenue/i).first();
    await expect(revenueMetric).toBeVisible({ timeout: 10_000 });
  });

  test("dashboard handles slow chart load gracefully", async ({ landlordPage }) => {
    await landlordPage.goto("/dashboard");
    await expect(
      landlordPage.locator("[class*='chart'], svg, [class*='card']").first()
    ).toBeVisible({ timeout: 15_000 });
  });

  test("landlord dashboard no longer shows 'Quy trình vận hành' workflow card", async ({ landlordPage }) => {
    await landlordPage.goto("/dashboard");
    await landlordPage.waitForLoadState("networkidle");
    const workflowCard = landlordPage.getByText(/Quy trình vận hành nhanh/i);
    await expect(workflowCard).toHaveCount(0);
  });

  test("admin dashboard still shows 'Lối tắt quản trị' shortcut card", async ({ adminPage }) => {
    await adminPage.goto("/dashboard");
    await adminPage.waitForLoadState("networkidle");
    const adminShortcut = adminPage.getByText(/Lối tắt quản trị/i);
    await expect(adminShortcut.first()).toBeVisible({ timeout: 10_000 });
  });
});
