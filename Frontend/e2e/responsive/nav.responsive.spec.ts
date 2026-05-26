import { test, expect } from "../fixtures/index";
import { expectMobileNav, expectDesktopSidebar, viewportClass } from "../fixtures/viewport.fixture";
import { sidebarNav, bottomTabBar } from "../helpers/selectors";

test.describe("Navigation responsiveness @responsive", () => {
  test("@responsive landlord nav adapts to viewport", async ({ landlordPage }) => {
    await landlordPage.goto("/dashboard");
    const vp = await viewportClass(landlordPage);
    if (vp === "mobile") {
      await expectMobileNav(landlordPage);
    } else {
      await expectDesktopSidebar(landlordPage);
    }
  });

  test("@responsive tenant nav adapts to viewport", async ({ tenantPage }) => {
    await tenantPage.goto("/tenant");
    const vp = await viewportClass(tenantPage);
    if (vp === "mobile") {
      await expect(bottomTabBar(tenantPage)).toBeVisible();
    } else {
      const nav = tenantPage.locator("nav").first();
      await expect(nav).toBeVisible();
    }
  });

  test("@responsive admin nav adapts to viewport", async ({ adminPage }) => {
    await adminPage.goto("/dashboard");
    const vp = await viewportClass(adminPage);
    if (vp === "mobile") {
      await expectMobileNav(adminPage);
    } else {
      await expect(sidebarNav(adminPage)).toBeVisible();
    }
  });

  test("@responsive 'More' sheet opens on mobile landlord", async ({ landlordPage }) => {
    const vp = await viewportClass(landlordPage);
    test.skip(vp !== "mobile", "Only mobile shows More button");
    await landlordPage.goto("/dashboard");
    await landlordPage.getByRole("button", { name: /thêm|^more$/i }).click();
    await expect(landlordPage.getByRole("dialog").or(landlordPage.locator("[role='menu']"))).toBeVisible();
  });
});
