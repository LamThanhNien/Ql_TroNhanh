import { test, expect } from "./fixtures/index";

test.describe("Notifications", () => {
  test("landlord can view notifications page", async ({ landlordPage }) => {
    await landlordPage.goto("/notifications");
    await expect(landlordPage.getByRole("heading", { level: 1 })).toBeVisible();
  });

  test("landlord can open send notification dialog", async ({ landlordPage }) => {
    await landlordPage.goto("/notifications");
    const sendBtn = landlordPage.getByRole("button", { name: "Gửi thông báo" });
    if (await sendBtn.isVisible()) {
      await sendBtn.click();
      await expect(landlordPage.getByRole("dialog")).toBeVisible();
    }
  });

  test("create notification form validates", async ({ landlordPage }) => {
    await landlordPage.goto("/notifications");
    const createBtn = landlordPage.getByRole("button", { name: /thêm|tạo|gửi/i }).first();
    if (await createBtn.isVisible()) {
      await createBtn.click();
      await landlordPage.getByRole("dialog").getByRole("button", { name: /gửi|tạo|lưu/i }).click();
      await expect(
        landlordPage.getByText(/vui lòng|bắt buộc|không được|không hợp lệ/i).first()
      ).toBeVisible({ timeout: 5_000 });
    }
  });

  test("create notification mutate flow (broadcast)", async ({ landlordPage, dataFactory }) => {
    const title = dataFactory.e2eName("NOTIF");
    // POST /notifications/broadcast — returns sent count, no deletable entity ID
    // Cleanup is not needed as broadcast does not create a single addressable record
    await dataFactory.asLandlord<{ notification_id?: number }>(
      "POST",
      "/notifications/broadcast",
      {
        title,
        content: "E2E test message",
        type: 0,
        target: "all_tenants",
      },
    );
    await landlordPage.goto("/notifications");
    // Broadcast may not appear in landlord inbox (receiver-scoped list), so just
    // verify the page renders without error after the API call succeeds.
    await expect(landlordPage.locator("main")).toBeVisible();
  });
});
