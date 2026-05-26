import { test, expect } from "../fixtures/index";
import { bottomTabBar } from "../helpers/selectors";
import { viewportClass } from "../fixtures/viewport.fixture";

test.describe("Tenant portal responsiveness @responsive", () => {
  test("@responsive tenant home renders cards on mobile/tablet", async ({ tenantPage }) => {
    await tenantPage.goto("/tenant");
    await expect(tenantPage.locator("[class*='card']").first()).toBeVisible({ timeout: 10_000 });
  });

  test("@responsive tenant bottom tabs visible on mobile", async ({ tenantPage }) => {
    const vp = await viewportClass(tenantPage);
    test.skip(vp !== "mobile", "Bottom tabs are mobile-only");
    await tenantPage.goto("/tenant");
    await expect(bottomTabBar(tenantPage)).toBeVisible();
  });

  test("@responsive tenant bills page renders", async ({ tenantPage }) => {
    await tenantPage.goto("/tenant/bills");
    await expect(tenantPage.getByRole("heading", { level: 1 })).toBeVisible();
  });

  test("@responsive tenant requests page renders", async ({ tenantPage }) => {
    await tenantPage.goto("/tenant/requests");
    await expect(tenantPage.getByRole("heading", { level: 1 })).toBeVisible();
  });
});
