import { test, expect } from "./fixtures/index";

test.describe("Room Management", () => {
  test("landlord can view rooms list", async ({ landlordPage }) => {
    await landlordPage.goto("/rooms");
    await expect(landlordPage.getByRole("heading", { level: 1 })).toBeVisible();
    await expect(landlordPage.locator("table, [class*='card']").first()).toBeVisible({
      timeout: 10_000,
    });
  });

  test("landlord can open create room dialog", async ({ landlordPage }) => {
    await landlordPage.goto("/rooms");
    const addBtn = landlordPage.getByRole("button", { name: /thêm|tạo/i });
    await addBtn.click();
    await expect(landlordPage.getByRole("dialog")).toBeVisible();
  });

  test("landlord can search rooms", async ({ landlordPage }) => {
    await landlordPage.goto("/rooms");
    const searchInput = landlordPage.getByPlaceholder(/tìm kiếm|search/i);
    if (await searchInput.isVisible()) {
      await searchInput.fill("101");
      await landlordPage.waitForTimeout(500);
    }
  });

  test("landlord can filter rooms by status", async ({ landlordPage }) => {
    await landlordPage.goto("/rooms");
    const statusFilter = landlordPage.locator("select, [role='combobox']").first();
    if (await statusFilter.isVisible()) {
      await statusFilter.click();
    }
  });

  test("create room form validates required fields", async ({ landlordPage }) => {
    await landlordPage.goto("/rooms");
    await landlordPage.getByRole("button", { name: /thêm|tạo/i }).click();
    await landlordPage.getByRole("dialog").getByRole("button", { name: /lưu|tạo/i }).click();
    await expect(
      landlordPage.getByText(/vui lòng|bắt buộc|không được|không hợp lệ/i).first()
    ).toBeVisible({ timeout: 5_000 });
  });

  test("create room mutate flow", async ({ landlordPage, dataFactory }) => {
    // RoomCreate schema: room_number (str ≤20, required), price (float, required),
    // area (float | None), description (str | None)
    // room_number column is String(20) — use a short unique suffix
    const suffix = Date.now().toString(36).slice(-5);
    const roomNumber = `E2E-${suffix}`;
    const created = await dataFactory.asLandlord<{ room_id: number }>("POST", "/rooms", {
      room_number: roomNumber,
      price: 3000000,
      area: 20,
      description: "E2E test room",
    });
    dataFactory.trackForCleanup(`/rooms/${created.room_id}`);
    await landlordPage.goto("/rooms");
    await landlordPage.waitForLoadState("networkidle");
    const search = landlordPage.getByPlaceholder(/tìm kiếm|search/i);
    await expect(search).toBeVisible({ timeout: 10_000 });
    await search.fill(roomNumber);
    // Search debounces 300ms then refetches; wait for the new XHR + a small render buffer.
    await landlordPage.waitForResponse((r) => r.url().includes("/api/v1/rooms") && r.url().includes("search="), { timeout: 5_000 }).catch(() => {});
    await expect(landlordPage.getByText(roomNumber).first()).toBeVisible({ timeout: 15_000 });
  });

  test("status filter is interactable", async ({ landlordPage }) => {
    await landlordPage.goto("/rooms");
    const tabs = landlordPage.getByRole("tab");
    if (await tabs.first().isVisible()) {
      await tabs.first().click();
      await landlordPage.waitForTimeout(300);
    }
    await expect(landlordPage.locator("main")).toBeVisible();
  });
});
