import { test, expect } from "../fixtures/index";
import { pageHeading, dataTable } from "../helpers/selectors";

test.describe("Accounts page (admin)", () => {
  test("admin views user list", async ({ adminPage }) => {
    await adminPage.goto("/accounts");
    await expect(pageHeading(adminPage)).toBeVisible();
    await expect(pageHeading(adminPage)).toContainText("Quản lý tài khoản");
    await expect(dataTable(adminPage)).toBeVisible({ timeout: 10_000 });
  });

  test("admin opens create user dialog with role select", async ({ adminPage }) => {
    await adminPage.goto("/accounts");
    await adminPage.getByRole("button", { name: /thêm tài khoản/i }).click();
    await expect(adminPage.getByRole("dialog")).toBeVisible();
    await expect(adminPage.getByLabel(/vai trò/i)).toBeVisible();
  });

  test("create user form validates required fields", async ({ adminPage }) => {
    await adminPage.goto("/accounts");
    await adminPage.getByRole("button", { name: /thêm tài khoản/i }).click();
    await adminPage.getByRole("dialog").getByRole("button", { name: /tạo|lưu/i }).click();
    await expect(adminPage.getByText(/không được để trống|không hợp lệ/i).first()).toBeVisible({ timeout: 5_000 });
  });

  test("landlord redirected from /accounts", async ({ landlordPage }) => {
    await landlordPage.goto("/accounts");
    await expect(landlordPage).toHaveURL(/\/dashboard/, { timeout: 10_000 });
  });
});
