import { test, expect } from "../fixtures/index";

test.describe("Profile page", () => {
  test("landlord can view profile with read-only info", async ({ landlordPage }) => {
    await landlordPage.goto("/profile");
    await expect(landlordPage.getByText("Hồ sơ cá nhân")).toBeVisible();
    // Read-only labels (not form fields)
    await expect(landlordPage.getByText("Họ tên", { exact: true })).toBeVisible();
    await expect(landlordPage.getByText("Tên đăng nhập", { exact: true })).toBeVisible();
    await expect(landlordPage.getByText("Vai trò", { exact: true })).toBeVisible();
  });

  test("admin can view profile", async ({ adminPage }) => {
    await adminPage.goto("/profile");
    await expect(adminPage.getByText("Hồ sơ cá nhân")).toBeVisible();
  });

  test("change-password form on profile validates required fields", async ({ landlordPage }) => {
    await landlordPage.goto("/profile");
    await landlordPage.getByRole("button", { name: "Đổi mật khẩu" }).click();
    await expect(
      landlordPage.getByText(/vui lòng nhập mật khẩu hiện tại|vui lòng/i).first()
    ).toBeVisible({ timeout: 5_000 });
  });

  test("change-password mismatch shows error on profile", async ({ landlordPage }) => {
    await landlordPage.goto("/profile");
    await landlordPage.getByLabel(/Mật khẩu hiện tại/).fill("Landlord@123456");
    await landlordPage.getByLabel(/Mật khẩu mới/).fill("NewPass@123");
    await landlordPage.getByLabel(/Xác nhận mật khẩu mới/).fill("DifferentPass@456");
    await landlordPage.getByRole("button", { name: "Đổi mật khẩu" }).click();
    // Validation error should appear immediately (before backend response)
    await expect(
      landlordPage.getByText("Mật khẩu xác nhận không khớp")
    ).toBeVisible({ timeout: 5_000 });
  });
});
