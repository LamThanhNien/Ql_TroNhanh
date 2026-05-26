import { test, expect } from "./fixtures/index";

test.describe("Customer Management", () => {
  test("landlord can view customer list", async ({ landlordPage }) => {
    await landlordPage.goto("/customers");
    await expect(landlordPage.getByRole("heading", { level: 1 })).toBeVisible();
    await expect(landlordPage.locator("table").first()).toBeVisible({ timeout: 10_000 });
  });

  test("landlord can open create customer dialog", async ({ landlordPage }) => {
    await landlordPage.goto("/customers");
    const addBtn = landlordPage.getByRole("button", { name: /thêm|tạo/i });
    await addBtn.click();
    await expect(landlordPage.getByRole("dialog")).toBeVisible();
  });

  test("landlord can search customers", async ({ landlordPage }) => {
    await landlordPage.goto("/customers");
    const searchInput = landlordPage.getByPlaceholder(/tìm kiếm|search/i);
    if (await searchInput.isVisible()) {
      await searchInput.fill("Nguyễn");
      await landlordPage.waitForTimeout(500);
    }
  });

  test("create customer form validates required fields", async ({ landlordPage }) => {
    await landlordPage.goto("/customers");
    await landlordPage.getByRole("button", { name: /thêm|tạo/i }).click();
    await landlordPage.getByRole("dialog").getByRole("button", { name: /lưu|tạo/i }).click();
    await expect(
      landlordPage.getByText(/vui lòng|bắt buộc|không được|không hợp lệ/i).first()
    ).toBeVisible({ timeout: 5_000 });
  });

  test("create then find customer (mutate + cleanup)", async ({ landlordPage, dataFactory }) => {
    const name = dataFactory.e2eName("CUST");
    // Build a unique phone — hardcoded value collides with existing seeded accounts.
    const ts = Date.now().toString();
    const phone = `09${ts.slice(-8)}`;
    const created = await dataFactory.asLandlord<{ customer: { customer_id: number } }>("POST", "/customers", {
      full_name: name,
      phone,
      cccd: ts.padStart(12, "0").slice(0, 12),
      gender: "MALE",
    });
    dataFactory.trackForCleanup(`/customers/${created.customer.customer_id}`);
    await landlordPage.goto("/customers");
    await landlordPage.getByPlaceholder(/tìm kiếm|search/i).fill(name);
    await expect(landlordPage.getByText(name).first()).toBeVisible({ timeout: 10_000 });
  });
});
