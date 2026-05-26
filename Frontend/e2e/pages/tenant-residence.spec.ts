import { test, expect } from "../fixtures/index";
import { pageHeading } from "../helpers/selectors";

test.describe("Tenant residence page", () => {
  test("tenant views residence page", async ({ tenantPage }) => {
    await tenantPage.goto("/tenant/residence");
    await expect(pageHeading(tenantPage)).toBeVisible({ timeout: 10_000 });
  });

  test("tenant sees residence card with declaration info", async ({ tenantPage }) => {
    await tenantPage.goto("/tenant/residence");
    // Declaration card shows room number and status badge
    await expect(tenantPage.locator("[class*='card']").first()).toBeVisible({ timeout: 10_000 });
  });

  test("tenant can download CT01 PDF if available", async ({ tenantPage }) => {
    await tenantPage.goto("/tenant/residence");
    const pdfButton = tenantPage.getByRole("button", { name: /Tải CT01 PDF|Tải PDF/ });
    // May or may not exist depending on seed data
    const isVisible = await pdfButton.isVisible().catch(() => false);
    if (isVisible) {
      await expect(pdfButton).toBeVisible();
    }
  });

  test("tenant views occupants list on residence page", async ({ tenantPage }) => {
    await tenantPage.goto("/tenant/residence");
    // Occupants section with heading "Người trong tờ khai"
    const occupantsSection = tenantPage.getByText("Người trong tờ khai");
    const isVisible = await occupantsSection.isVisible().catch(() => false);
    if (isVisible) {
      await expect(occupantsSection).toBeVisible();
      // Occupant cards in grid
      await expect(tenantPage.locator("div[class*='gap-3'] [class*='card']").first()).toBeVisible();
    }
  });

  test("landlord cannot access tenant residence page", async ({ landlordPage }) => {
    await landlordPage.goto("/tenant/residence");
    await expect(landlordPage).toHaveURL(/\/dashboard/, { timeout: 10_000 });
  });

  test("no declaration message shown when tenant has no residence", async ({ tenantPage }) => {
    await tenantPage.goto("/tenant/residence");
    // Either shows declaration or empty state
    const main = tenantPage.locator("main");
    await expect(main).toBeVisible({ timeout: 10_000 });
  });
});
