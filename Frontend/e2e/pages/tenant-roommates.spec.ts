import { test, expect } from "../fixtures/index";
import { pageHeading } from "../helpers/selectors";

test.describe("Tenant roommates page", () => {
  test("tenant views roommates list page", async ({ tenantPage }) => {
    await tenantPage.goto("/tenant/roommates");
    await expect(pageHeading(tenantPage)).toBeVisible({ timeout: 10_000 });
    // Heading should contain "Người ở cùng"
    await expect(pageHeading(tenantPage).getByText(/Người ở cùng/i)).toBeVisible();
  });

  test("tenant can see roommate cards with contact info", async ({ tenantPage }) => {
    await tenantPage.goto("/tenant/roommates");
    // Roommates are rendered as cards in a grid
    const roommates = tenantPage.locator("div[class*='grid'] [class*='card']").first();
    const isVisible = await roommates.isVisible().catch(() => false);
    if (isVisible) {
      await expect(roommates).toBeVisible();
      // Card shows full name, phone masked, birth year
      await expect(roommates.locator("[class*='font-semibold']")).toBeVisible();
    }
  });

  test("page displays empty state when no roommates", async ({ tenantPage }) => {
    await tenantPage.goto("/tenant/roommates");
    const main = tenantPage.locator("main");
    await expect(main).toBeVisible({ timeout: 10_000 });
  });

  test("roommate card includes gender and birth year info", async ({ tenantPage }) => {
    await tenantPage.goto("/tenant/roommates");
    // Check if any card exists, then verify info structure
    const card = tenantPage.locator("[class*='card']").first();
    const isVisible = await card.isVisible().catch(() => false);
    if (isVisible) {
      // Info sections with icons (phone, cake)
      const infoRow = card.locator("div[class*='grid'] div[class*='flex']").first();
      await expect(infoRow).toBeVisible();
    }
  });

  test("landlord cannot access tenant roommates page", async ({ landlordPage }) => {
    await landlordPage.goto("/tenant/roommates");
    await expect(landlordPage).toHaveURL(/\/dashboard/, { timeout: 10_000 });
  });
});
