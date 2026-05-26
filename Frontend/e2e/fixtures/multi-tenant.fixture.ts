/**
 * Multi-tenant E2E fixture — admin + 3 landlords from seed_multi_tenant.py.
 *
 * Run `python seed_multi_tenant.py --yes` before invoking these tests.
 *
 * Credentials provided by the seed script:
 *   admin       / Admin@123456
 *   landlord_a  / Landlord@123456
 *   landlord_b  / Landlord@123456
 *   landlord_c  / Landlord@123456  (LOCKED)
 *   tenant_a1   / Tenant@123456
 */

import { test as base, type Page } from "@playwright/test";

const MT_ACCOUNTS = {
  admin: { username: "admin", password: "Admin@123456" },
  landlord_a: { username: "landlord_a", password: "Landlord@123456" },
  landlord_b: { username: "landlord_b", password: "Landlord@123456" },
  landlord_c: { username: "landlord_c", password: "Landlord@123456" },
  tenant_a1: { username: "tenant_a1", password: "Tenant@123456" },
} as const;

const API_BASE = "http://127.0.0.1:8001/api/v1";

type Credentials = { username: string; password: string };

const tokenCache = new Map<string, { access_token: string; user: Record<string, unknown> }>();

async function getToken(creds: Credentials) {
  let cached = tokenCache.get(creds.username);
  if (cached) return cached;
  const res = await fetch(`${API_BASE}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username: creds.username, password: creds.password }),
  });
  const body = await res.json();
  if (!body.data?.access_token) {
    throw new Error(`Login failed for ${creds.username}: ${JSON.stringify(body)}`);
  }
  cached = { access_token: body.data.access_token, user: body.data.user };
  tokenCache.set(creds.username, cached);
  return cached;
}

async function setupAuth(page: Page, creds: Credentials) {
  const { access_token, user } = await getToken(creds);
  await page.route("**/api/v1/auth/refresh", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        success: true,
        message: "OK",
        data: { access_token },
        pagination: null,
      }),
    });
  });
  await page.goto("/login", { waitUntil: "commit" });
  await page.evaluate((userData) => {
    sessionStorage.setItem("user", JSON.stringify(userData));
  }, user);
}

type MtFixtures = {
  adminPage: Page;
  landlordAPage: Page;
  landlordBPage: Page;
  tenantA1Page: Page;
};

export const test = base.extend<MtFixtures>({
  adminPage: async ({ page }, mount) => {
    await setupAuth(page, MT_ACCOUNTS.admin);
    await page.goto("/admin");
    await page.waitForLoadState("networkidle");
    await mount(page);
  },
  landlordAPage: async ({ page }, mount) => {
    await setupAuth(page, MT_ACCOUNTS.landlord_a);
    await page.goto("/dashboard");
    await page.waitForLoadState("networkidle");
    await mount(page);
  },
  landlordBPage: async ({ page }, mount) => {
    await setupAuth(page, MT_ACCOUNTS.landlord_b);
    await page.goto("/dashboard");
    await page.waitForLoadState("networkidle");
    await mount(page);
  },
  tenantA1Page: async ({ page }, mount) => {
    await setupAuth(page, MT_ACCOUNTS.tenant_a1);
    await page.goto("/tenant");
    await page.waitForLoadState("networkidle");
    await mount(page);
  },
});

export { expect } from "@playwright/test";
export { MT_ACCOUNTS };
