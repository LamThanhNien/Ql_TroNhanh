import { test, expect } from "../fixtures/index";
import { viewportClass } from "../fixtures/viewport.fixture";

test.describe("DataTable responsiveness @responsive", () => {
  test("@responsive rooms list renders on all viewports", async ({ landlordPage }) => {
    await landlordPage.goto("/rooms");
    await expect(landlordPage.locator("main")).toBeVisible();
    const tableOrCards = landlordPage.locator("table, [class*='card']").first();
    await expect(tableOrCards).toBeVisible({ timeout: 10_000 });
  });

  test("@responsive customers list renders on all viewports", async ({ landlordPage }) => {
    await landlordPage.goto("/customers");
    const tableOrCards = landlordPage.locator("table, [class*='card']").first();
    await expect(tableOrCards).toBeVisible({ timeout: 10_000 });
  });

  test("@responsive bills list renders on all viewports", async ({ landlordPage }) => {
    await landlordPage.goto("/bills");
    const tableOrCards = landlordPage.locator("table, [class*='card']").first();
    await expect(tableOrCards).toBeVisible({ timeout: 10_000 });
  });

  test("@responsive horizontal scroll fallback on mobile", async ({ landlordPage }) => {
    const vp = await viewportClass(landlordPage);
    test.skip(vp !== "mobile", "Only check overflow on mobile");
    await landlordPage.goto("/payments");
    const wrapper = landlordPage.locator("[class*='overflow-x'], [class*='card']").first();
    await expect(wrapper).toBeVisible({ timeout: 10_000 });
  });
});
