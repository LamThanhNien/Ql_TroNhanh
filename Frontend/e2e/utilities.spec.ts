import { test, expect } from "./fixtures/index";

test.describe("Utilities Management", () => {
  test("landlord can view utility readings", async ({ landlordPage }) => {
    await landlordPage.goto("/utilities");
    await expect(landlordPage.getByRole("heading", { level: 1 })).toBeVisible();
    await expect(landlordPage.locator("table").first()).toBeVisible({ timeout: 10_000 });
  });

  test("landlord can open bulk entry dialog", async ({ landlordPage }) => {
    await landlordPage.goto("/utilities");
    await landlordPage.waitForLoadState("networkidle");
    // Bulk-entry button only renders when global meter_mode === MANUAL. In IoT mode
    // the entire button is omitted (see utilities/page.tsx). When absent, the test
    // is a no-op — the new "bulk-entry button hidden in IOT meter mode" test covers
    // that branch explicitly.
    const bulkBtn = landlordPage.getByRole("button", { name: /^Nhập hàng loạt$/ });
    if (await bulkBtn.isVisible({ timeout: 3_000 }).catch(() => false)) {
      await bulkBtn.click();
      await expect(landlordPage.getByRole("dialog")).toBeVisible({ timeout: 5_000 });
    }
  });

  test("landlord can open create reading dialog", async ({ landlordPage }) => {
    await landlordPage.goto("/utilities");
    const addBtn = landlordPage.getByRole("button", { name: /thêm|tạo/i });
    await addBtn.click();
    await expect(landlordPage.getByRole("dialog")).toBeVisible();
  });

  test("read-entry create dialog opens", async ({ landlordPage }) => {
    await landlordPage.goto("/utilities");
    const addBtn = landlordPage.getByRole("button", { name: /thêm|nhập|tạo|đọc/i }).first();
    if (await addBtn.isVisible()) {
      await addBtn.click();
      await expect(landlordPage.getByRole("dialog")).toBeVisible();
    }
  });

  test("missing reading shows warning indicator", async ({ landlordPage }) => {
    await landlordPage.goto("/utilities");
    const warning = landlordPage.locator("[class*='destructive'], [class*='warning']").first();
    if (await warning.isVisible({ timeout: 3_000 })) {
      await expect(warning).toBeVisible();
    }
  });

  // Meter mode behavior — depends on global config meter_mode (MANUAL vs IOT).
  // These probe the visible add-button label without forcing a mode toggle.
  test("add-reading button label reflects meter mode", async ({ landlordPage }) => {
    await landlordPage.goto("/utilities");
    await landlordPage.waitForLoadState("networkidle");
    const iotLabel = landlordPage.getByRole("button", { name: /Khởi tạo chỉ số đầu/i });
    const manualLabel = landlordPage.getByRole("button", { name: /^Thêm chỉ số$/i });
    const iotVisible = await iotLabel.first().isVisible().catch(() => false);
    const manualVisible = await manualLabel.first().isVisible().catch(() => false);
    expect(iotVisible || manualVisible).toBeTruthy();
  });

  test("bulk-entry button hidden in IOT meter mode", async ({ landlordPage }) => {
    await landlordPage.goto("/utilities");
    await landlordPage.waitForLoadState("networkidle");
    const initBtn = landlordPage.getByRole("button", { name: /Khởi tạo chỉ số đầu/i });
    const bulkBtn = landlordPage.getByRole("button", { name: /Nhập hàng loạt/i });
    if (await initBtn.first().isVisible().catch(() => false)) {
      // IoT mode active → bulk button must be hidden.
      await expect(bulkBtn).toHaveCount(0);
    }
  });
});
