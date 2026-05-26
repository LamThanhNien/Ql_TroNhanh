import { test, expect } from "./fixtures/index";

test.describe("Onboarding wizard", () => {
  test("landlord can open the wizard and sees stepper", async ({ landlordPage }) => {
    await landlordPage.goto("/onboarding");
    await expect(landlordPage.getByRole("heading", { name: /Onboarding chủ trọ/i })).toBeVisible({
      timeout: 15_000,
    });
  });

  test("wizard renders Step 1 (rooms) by default", async ({ landlordPage }) => {
    await landlordPage.goto("/onboarding");
    await landlordPage.waitForLoadState("networkidle");
    const step1Heading = landlordPage.getByText(/Nhập phòng/i).first();
    await expect(step1Heading).toBeVisible({ timeout: 15_000 });
  });

  test("admin can also access onboarding wizard", async ({ adminPage }) => {
    await adminPage.goto("/onboarding");
    await expect(adminPage.locator("main")).toBeVisible({ timeout: 15_000 });
  });

  test("tenant is not allowed on onboarding page", async ({ tenantPage }) => {
    await tenantPage.goto("/onboarding");
    // Tenant should be redirected away or see a forbidden state — verify NOT on the wizard heading.
    const wizardHeading = tenantPage.getByRole("heading", { name: /Onboarding chủ trọ/i });
    await expect(wizardHeading).toHaveCount(0);
  });
});
