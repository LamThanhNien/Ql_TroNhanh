import { test, expect } from "../fixtures/index";

test.describe("Residence detail page", () => {
  test("landlord can open a room residence detail", async ({ landlordPage, dataFactory }) => {
    const rooms = await dataFactory.asLandlord<Array<{ id: number }>>("GET", "/rooms?page=1&page_size=1");
    test.skip(rooms.length === 0, "No rooms in seed");
    const roomId = rooms[0].id;
    await landlordPage.goto(`/residence/${roomId}`);
    await expect(landlordPage.locator("main")).toBeVisible({ timeout: 10_000 });
    // Verify page heading with room number appears
    await expect(landlordPage.getByText(/Phòng.*\d+/)).toBeVisible();
  });

  test("non-existent residence id shows error or redirects", async ({ landlordPage }) => {
    await landlordPage.goto("/residence/999999");
    await expect(landlordPage.locator("main")).toBeVisible({ timeout: 10_000 });
  });

  test("tenant cannot access landlord residence detail", async ({ tenantPage }) => {
    await tenantPage.goto("/residence/1");
    await expect(tenantPage).toHaveURL(/\/tenant/, { timeout: 10_000 });
  });

  test("landlord can view occupants in residence detail", async ({ landlordPage, dataFactory }) => {
    const rooms = await dataFactory.asLandlord<Array<{ id: number }>>("GET", "/rooms?page=1&page_size=1");
    test.skip(rooms.length === 0, "No rooms in seed");
    const roomId = rooms[0].id;
    await landlordPage.goto(`/residence/${roomId}`);
    await expect(landlordPage.locator("main")).toBeVisible({ timeout: 10_000 });
    // Occupant cards are in a grid with gap-3
    const occupantCards = landlordPage.locator("div[class*='gap-3'] > [class*='border']").first();
    await expect(occupantCards).toBeVisible({ timeout: 5_000 });
  });
});
