import { test, expect } from "../fixtures/index";

test.describe("IoT pages", () => {
  test("landlord views IoT device list", async ({ landlordPage }) => {
    await landlordPage.goto("/iot");
    await expect(landlordPage.getByRole("heading", { name: "Thiết bị IoT" })).toBeVisible();
    await expect(landlordPage.locator("main")).toBeVisible();
  });

  test("monitoring page renders", async ({ landlordPage }) => {
    await landlordPage.goto("/iot/monitoring");
    await expect(landlordPage.getByRole("heading", { name: "Giám sát IoT" })).toBeVisible();
    await expect(landlordPage.locator("main")).toBeVisible();
  });

  test("period selector is interactable on monitoring page", async ({ landlordPage }) => {
    await landlordPage.goto("/iot/monitoring");
    const periodSelect = landlordPage.locator("[role='combobox']").first();
    if (await periodSelect.isVisible()) {
      await periodSelect.click();
      await landlordPage.keyboard.press("Escape");
    }
  });

  test("device detail page renders with title", async ({ landlordPage }) => {
    await landlordPage.goto("/iot/test-device");
    await expect(landlordPage.getByRole("heading", { name: "Chi tiết thiết bị" })).toBeVisible({ timeout: 10_000 });
    await expect(landlordPage.locator("main")).toBeVisible();
  });

  test("device detail back link visible", async ({ landlordPage }) => {
    await landlordPage.goto("/iot/test-device");
    const backButton = landlordPage.getByRole("button").locator("svg").first();
    await expect(backButton.locator("..")).toBeVisible({ timeout: 10_000 });
  });

  test("tenant redirected from /iot", async ({ tenantPage }) => {
    await tenantPage.goto("/iot");
    await expect(tenantPage).toHaveURL(/\/tenant/, { timeout: 10_000 });
  });

  test("landlord allowed on /iot/monitoring", async ({ landlordPage }) => {
    await landlordPage.goto("/iot/monitoring");
    await expect(landlordPage).toHaveURL(/\/iot\/monitoring/, { timeout: 10_000 });
  });
});
