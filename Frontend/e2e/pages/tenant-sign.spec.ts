import { test, expect } from "../fixtures/index";
import { pageHeading } from "../helpers/selectors";

test.describe("Tenant contract sign page", () => {
  test("invalid contract id shows error", async ({ tenantPage }) => {
    await tenantPage.goto("/tenant/sign/999999");
    await expect(tenantPage.locator("main")).toBeVisible({ timeout: 10_000 });
    await expect(
      tenantPage.getByText(/không thể tải nội dung hợp đồng/i)
    ).toBeVisible({ timeout: 10_000 });
  });

  test("signature element mounts on valid pending contract", async ({
    tenantPage,
    dataFactory,
  }) => {
    // Fetch tenant's contracts to find one pending signature
    const contracts = await dataFactory.asLandlord<
      Array<{ id: number; status: number }>
    >("GET", "/contracts?page=1&page_size=100");

    // Find a contract that is in DRAFT (0) or LANDLORD_SIGNED (1) status
    const pending = contracts.find(
      (c) => c.status === 0 || c.status === 1
    );
    test.skip(!pending, "No pending contract in seed");

    await tenantPage.goto(`/tenant/sign/${pending!.id}`);
    await expect(tenantPage.locator("main")).toBeVisible({ timeout: 10_000 });

    // Click button to proceed to sign step
    await tenantPage
      .getByRole("button", { name: /tiến hành ký hợp đồng/i })
      .click();

    // Signature canvas element should be visible after clicking the sign button
    // The signature component renders a <canvas> element inside SignatureCanvas
    await expect(
      tenantPage.locator("canvas").first()
    ).toBeVisible({ timeout: 10_000 });
  });
});
