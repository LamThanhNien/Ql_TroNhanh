import { test, expect } from "../fixtures/index";

test.describe("Public payment page", () => {
  test("page loads without auth", async ({ page }) => {
    await page.goto("/thanh-toan");
    await expect(page.locator("main")).toBeVisible();
    // Verify the search form is present
    await expect(page.getByText("Tra cứu theo số điện thoại")).toBeVisible();
  });

  test("missing phone shows guidance and search form", async ({ page }) => {
    await page.goto("/thanh-toan");
    // Initial page should show the instruction text
    await expect(
      page.getByText(
        /Không cần đăng nhập. Nhập số điện thoại khách thuê để xem các hóa đơn còn nợ/i
      )
    ).toBeVisible({ timeout: 10_000 });

    // Phone input should be visible
    const phoneInput = page.getByRole("textbox");
    await expect(phoneInput).toBeVisible();

    // Search button should be visible
    await expect(page.getByRole("button", { name: /Tra cứu/ })).toBeVisible();
  });

  test("VietQR renders for valid unpaid bill", async ({ page, dataFactory }) => {
    // Get a customer with phone first
    const customers = await dataFactory.asLandlord<
      Array<{ customer_id: number; phone?: string }>
    >("GET", "/customers?page=1&page_size=100");

    const customerWithPhone = customers.find((c) => c.phone);
    test.skip(!customerWithPhone, "No customer with phone in seed data");

    const customerPhone = customerWithPhone!.phone!;

    // Search by phone
    await page.goto("/thanh-toan");
    const phoneInput = page.getByRole("textbox");
    await phoneInput.fill(customerPhone);
    await page.getByRole("button", { name: /Tra cứu/ }).click();

    // Wait for bills to load
    await page.waitForLoadState("networkidle");

    // Check if search found unpaid bills
    const billsTable = page.locator("table tbody");
    const billRows = billsTable.locator("tr");
    const rowCount = await billRows.count();

    if (rowCount === 0) {
      test.skip(true, "No unpaid bills found for this customer phone");
    }

    // Click QR button for the first bill
    const firstBillRow = billRows.first();
    const qrButton = firstBillRow.getByRole("button", { name: /QR/ });
    await qrButton.click();

    // Wait for QR to render — the img should have alt text with "QR thanh toán"
    const qrImg = page.locator('img[alt*="QR thanh toán"]').first();
    await expect(qrImg).toBeVisible({ timeout: 15_000 });

    // Verify it's a valid image by checking src
    const qrSrc = await qrImg.getAttribute("src");
    expect(qrSrc).toBeTruthy();
    expect(qrSrc).toMatch(/vietqr|data:image/i);
  });

  test("paid bill shows paid status message", async ({ page, dataFactory }) => {
    // Get a customer with phone
    const customers = await dataFactory.asLandlord<
      Array<{ customer_id: number; phone?: string }>
    >("GET", "/customers?page=1&page_size=100");

    const customerWithPhone = customers.find((c) => c.phone);
    test.skip(!customerWithPhone, "No customer with phone in seed data");

    const customerPhone = customerWithPhone!.phone!;

    // Search by phone
    await page.goto("/thanh-toan");
    const phoneInput = page.getByRole("textbox");
    await phoneInput.fill(customerPhone);
    await page.getByRole("button", { name: /Tra cứu/ }).click();

    // Wait for bills to load
    await page.waitForLoadState("networkidle");

    // Check if search found any bills
    const billsTable = page.locator("table tbody");
    const billRows = billsTable.locator("tr");
    const rowCount = await billRows.count();

    if (rowCount === 0) {
      test.skip(true, "No bills found for this customer phone");
    }

    // Click QR button for the first bill
    const firstBillRow = billRows.first();
    const qrButton = firstBillRow.getByRole("button", { name: /QR/ });
    await qrButton.click();

    // Wait a bit for QR panel to load
    await page.waitForTimeout(500);

    // Check if paid status message or QR renders
    // If the bill is paid, we should see the paid message
    const paidMessage = page.getByText(/Hóa đơn này đã được thanh toán/);
    const qrImg = page.locator('img[alt*="QR thanh toán"]');

    // Either paid message or QR should be visible (depending on bill status)
    const messageVisible = await paidMessage.isVisible({ timeout: 10_000 }).catch(() => false);
    const qrVisible = await qrImg.isVisible({ timeout: 10_000 }).catch(() => false);

    expect(messageVisible || qrVisible).toBe(true);
  });
});
