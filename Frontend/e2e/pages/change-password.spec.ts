import { test, expect } from "../fixtures/index";

const API_BASE = "http://127.0.0.1:8001/api/v1";
const ORIG = "Landlord@123456";
const NEW_PWD = "Landlord@654321";

test.describe("Change password page", () => {
  test("page renders for landlord", async ({ landlordPage }) => {
    await landlordPage.goto("/change-password");
    await expect(landlordPage.getByLabel("Mật khẩu hiện tại")).toBeVisible();
    await expect(landlordPage.getByLabel("Mật khẩu mới", { exact: true })).toBeVisible();
    await expect(landlordPage.getByLabel("Xác nhận mật khẩu mới")).toBeVisible();
  });

  test("submitting empty form shows validation", async ({ landlordPage }) => {
    await landlordPage.goto("/change-password");
    await landlordPage.getByRole("button", { name: "Đổi mật khẩu" }).click();
    await expect(landlordPage.getByText(/nhập mật khẩu|xác nhận|ít nhất/i).first()).toBeVisible({ timeout: 5_000 });
  });

  test("password mismatch shows error", async ({ landlordPage }) => {
    await landlordPage.goto("/change-password");
    await landlordPage.getByLabel("Mật khẩu hiện tại").fill(ORIG);
    await landlordPage.getByLabel("Mật khẩu mới", { exact: true }).fill(NEW_PWD);
    await landlordPage.getByLabel("Xác nhận mật khẩu mới").fill("DifferentPass@123");
    await landlordPage.getByRole("button", { name: "Đổi mật khẩu" }).click();
    await expect(landlordPage.getByText(/không khớp/i).first()).toBeVisible({ timeout: 5_000 });
  });

  test("change password success then revert via API", async ({ landlordPage }) => {
    let passwordChanged = false;

    try {
      // Change password through UI
      await landlordPage.goto("/change-password");
      await landlordPage.getByLabel("Mật khẩu hiện tại").fill(ORIG);
      await landlordPage.getByLabel("Mật khẩu mới", { exact: true }).fill(NEW_PWD);
      await landlordPage.getByLabel("Xác nhận mật khẩu mới").fill(NEW_PWD);
      await landlordPage.getByRole("button", { name: "Đổi mật khẩu" }).click();
      // After click, the password is changed on the backend regardless of UI assertion outcome
      passwordChanged = true;
      // Now assert the success toast
      await expect(landlordPage.getByText(/thành công/i).first()).toBeVisible({ timeout: 10_000 });
    } finally {
      if (passwordChanged) {
        // Revert password via raw fetch — must succeed regardless of test outcome
        const loginRes = await fetch(`${API_BASE}/auth/login`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ username: "landlord", password: NEW_PWD }),
        });
        const loginBody = await loginRes.json();
        if (!loginBody.data?.access_token) {
          throw new Error(`CRITICAL: failed to relogin with new password — landlord account locked: ${JSON.stringify(loginBody)}`);
        }
        const newToken = loginBody.data.access_token;
        const revertRes = await fetch(`${API_BASE}/auth/change-password`, {
          method: "PUT",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${newToken}`,
          },
          body: JSON.stringify({ old_password: NEW_PWD, new_password: ORIG }),
        });
        if (!revertRes.ok) {
          throw new Error(`CRITICAL: failed to revert landlord password: ${revertRes.status} ${await revertRes.text()}`);
        }
      }
    }
  });
});
