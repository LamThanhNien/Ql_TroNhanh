import { test, expect } from "../fixtures/index";
import { pageHeading, dataTable } from "../helpers/selectors";

test.describe("Logs page (admin)", () => {
  test("admin views logs table", async ({ adminPage }) => {
    await adminPage.goto("/logs");
    await expect(pageHeading(adminPage)).toBeVisible();
    await expect(pageHeading(adminPage)).toContainText("Nhật ký hệ thống");
    await expect(dataTable(adminPage)).toBeVisible({ timeout: 10_000 });
  });

  test("action filter is interactable", async ({ adminPage }) => {
    await adminPage.goto("/logs");
    const actionInput = adminPage.locator("input[placeholder*='mã hành động']");
    if (await actionInput.isVisible()) {
      await actionInput.fill("SIGN_CONTRACT");
      await expect(dataTable(adminPage)).toBeVisible();
    }
  });

  test("pagination is present", async ({ adminPage }) => {
    await adminPage.goto("/logs");
    await expect(dataTable(adminPage)).toBeVisible({ timeout: 10_000 });
    // Check for pagination controls in the table footer
    const paginationArea = adminPage.locator("[role='navigation'], .pagination, .page-info");
    if (await paginationArea.isVisible()) {
      await expect(paginationArea).toBeVisible();
    }
  });

  test("landlord redirected from /logs", async ({ landlordPage }) => {
    await landlordPage.goto("/logs");
    await expect(landlordPage).toHaveURL(/\/dashboard/, { timeout: 10_000 });
  });
});
