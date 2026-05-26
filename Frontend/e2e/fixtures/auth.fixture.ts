import { test as base, type Page } from "@playwright/test";

type Credentials = { username: string; password: string };

const ACCOUNTS = {
  admin: { username: "admin", password: "Admin@123456" },
  landlord: { username: "landlord", password: "Landlord@123456" },
  tenant: { username: "tenant_an", password: "Tenant@123456" },
} as const;

const API_BASE = "http://127.0.0.1:8001/api/v1";

// Global cache — persists across all tests in the same worker process.
// Uses Node.js fetch (not browser) to avoid Playwright context issues.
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

/**
 * Inject auth state into the page so AuthProvider picks it up.
 * Mocks the refresh endpoint since Secure cookies don't work on HTTP.
 */
async function setupAuth(page: Page, creds: Credentials) {
  const { access_token, user } = await getToken(creds);

  // Mock refresh endpoint — Secure cookie can't be stored on HTTP localhost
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

  // Go to login page to access sessionStorage, then inject user data
  await page.goto("/login", { waitUntil: "commit" });
  await page.evaluate(
    (userData) => {
      sessionStorage.setItem("user", JSON.stringify(userData));
    },
    user
  );
}

async function loginViaUI(page: Page, creds: Credentials) {
  await page.goto("/login");
  await page.getByLabel("Tên đăng nhập").fill(creds.username);
  await page.getByLabel("Mật khẩu").fill(creds.password);
  await page.getByRole("button", { name: "Đăng nhập" }).click();
}

type AuthFixtures = {
  adminPage: Page;
  landlordPage: Page;
  tenantPage: Page;
  loginAs: (page: Page, role: keyof typeof ACCOUNTS) => Promise<void>;
};

export const test = base.extend<AuthFixtures>({
  adminPage: async ({ page }, mountFixture) => {
    await setupAuth(page, ACCOUNTS.admin);
    await page.goto("/dashboard");
    await page.waitForLoadState("networkidle");
    await mountFixture(page);
  },
  landlordPage: async ({ page }, mountFixture) => {
    await setupAuth(page, ACCOUNTS.landlord);
    await page.goto("/dashboard");
    await page.waitForLoadState("networkidle");
    await mountFixture(page);
  },
  tenantPage: async ({ page }, mountFixture) => {
    await setupAuth(page, ACCOUNTS.tenant);
    await page.goto("/tenant");
    await page.waitForLoadState("networkidle");
    await mountFixture(page);
  },
  loginAs: async ({}, mountFixture) => {
    const fn = async (page: Page, role: keyof typeof ACCOUNTS) => {
      await loginViaUI(page, ACCOUNTS[role]);
    };
    await mountFixture(fn);
  },
});

export { expect } from "@playwright/test";
export { ACCOUNTS };
