import { test as base, request as pwRequest } from "@playwright/test";
import { ApiHelper } from "../helpers/api.helper";

const API_BASE = "http://127.0.0.1:8001/api/v1";
const E2E_PREFIX = "TEST-E2E-";

const tokenCache = new Map<string, string>();

async function loginCached(username: string, password: string): Promise<string> {
  let tok = tokenCache.get(username);
  if (tok) return tok;
  const res = await fetch(`${API_BASE}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  const body = await res.json();
  if (!body.data?.access_token) {
    throw new Error(`data.fixture login failed: ${JSON.stringify(body)}`);
  }
  tok = body.data.access_token as string;
  tokenCache.set(username, tok);
  return tok;
}

type CreatedRef = { path: string };

export interface DataFactory {
  e2eName(suffix: string): string;
  asLandlord<T = unknown>(method: "GET" | "POST" | "PUT" | "PATCH" | "DELETE", path: string, data?: Record<string, unknown>): Promise<T>;
  asAdmin<T = unknown>(method: "GET" | "POST" | "PUT" | "PATCH" | "DELETE", path: string, data?: Record<string, unknown>): Promise<T>;
  trackForCleanup(deletePath: string): void;
}

type DataFixtures = { dataFactory: DataFactory };

export const test = base.extend<DataFixtures>({
  dataFactory: async ({}, use) => {
    const created: CreatedRef[] = [];

    async function callApi<T>(
      role: "landlord" | "admin",
      method: "GET" | "POST" | "PUT" | "PATCH" | "DELETE",
      path: string,
      data?: Record<string, unknown>,
    ): Promise<T> {
      const creds = role === "admin"
        ? { u: "admin", p: "Admin@123456" }
        : { u: "landlord", p: "Landlord@123456" };
      const token = await loginCached(creds.u, creds.p);
      const ctx = await pwRequest.newContext();
      const helper = new ApiHelper(ctx);
      let res;
      switch (method) {
        case "GET": res = await helper.getWithAuth(path, token); break;
        case "POST": res = await helper.postWithAuth(path, token, data ?? {}); break;
        case "PUT": res = await helper.putWithAuth(path, token, data ?? {}); break;
        case "PATCH": res = await helper.patchWithAuth(path, token, data ?? {}); break;
        case "DELETE": res = await helper.deleteWithAuth(path, token); break;
      }
      try {
        const body = await res.json();
        if (!res.ok()) {
          throw new Error(`API ${method} ${path} -> ${res.status()}: ${JSON.stringify(body)}`);
        }
        return body.data as T;
      } finally {
        await ctx.dispose();
      }
    }

    const factory: DataFactory = {
      e2eName: (suffix) => `${E2E_PREFIX}${suffix}-${Date.now().toString(36)}`,
      asLandlord: (method, path, data) => callApi("landlord", method, path, data),
      asAdmin: (method, path, data) => callApi("admin", method, path, data),
      trackForCleanup: (deletePath) => {
        created.push({ path: deletePath });
      },
    };

    await use(factory);

    // Cleanup — delete in reverse creation order, never throw
    for (const ref of created.reverse()) {
      try {
        await callApi("landlord", "DELETE", ref.path);
      } catch (err) {
        try {
          await callApi("admin", "DELETE", ref.path);
        } catch (err2) {
          console.warn(`[data.fixture] cleanup failed for ${ref.path}:`, err2);
        }
      }
    }
  },
});

export { expect } from "@playwright/test";
export { E2E_PREFIX };
