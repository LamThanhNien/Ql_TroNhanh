import { test, expect } from "../fixtures/index";

test.describe("Landlord profile page", () => {
  test("landlord can view landlord-profile page", async ({ landlordPage }) => {
    await landlordPage.goto("/landlord-profile");
    await expect(landlordPage.getByRole("heading", { name: "Hồ sơ chủ trọ" })).toBeVisible();
    await expect(landlordPage.getByText("Thông tin pháp lý và vận hành")).toBeVisible();
  });

  test("landlord-profile form displays key fields", async ({ landlordPage }) => {
    await landlordPage.goto("/landlord-profile");
    await expect(landlordPage.getByLabel("Họ và tên")).toBeVisible();
    await expect(landlordPage.getByLabel("Số CCCD")).toBeVisible();
    await expect(landlordPage.getByLabel("Số điện thoại")).toBeVisible();
    await expect(landlordPage.getByLabel("Ngày sinh")).toBeVisible();
  });

  test("admin redirected away from landlord-profile", async ({ adminPage }) => {
    await adminPage.goto("/landlord-profile");
    await expect(adminPage).toHaveURL(/\/dashboard/, { timeout: 10_000 });
  });

  test("tenant redirected away from landlord-profile", async ({ tenantPage }) => {
    await tenantPage.goto("/landlord-profile");
    await expect(tenantPage).toHaveURL(/\/tenant/, { timeout: 10_000 });
  });
});
