import type { APIRequestContext } from "@playwright/test";

const API_BASE = "http://127.0.0.1:8001/api/v1";

export class ApiHelper {
  constructor(private request: APIRequestContext) {}

  async login(username: string, password: string) {
    const res = await this.request.post(`${API_BASE}/auth/login`, {
      data: { username, password },
    });
    const body = await res.json();
    return body.data as { access_token: string; user: Record<string, unknown> };
  }

  async getWithAuth(path: string, token: string) {
    return this.request.get(`${API_BASE}${path}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
  }

  async getList<T = unknown>(path: string, token: string): Promise<T[]> {
    const res = await this.getWithAuth(path, token);
    const body = await res.json();
    return (body.data ?? []) as T[];
  }

  async postWithAuth(path: string, token: string, data: Record<string, unknown>) {
    return this.request.post(`${API_BASE}${path}`, {
      headers: { Authorization: `Bearer ${token}` },
      data,
    });
  }

  async patchWithAuth(path: string, token: string, data: Record<string, unknown>) {
    return this.request.patch(`${API_BASE}${path}`, {
      headers: { Authorization: `Bearer ${token}` },
      data,
    });
  }

  async putWithAuth(path: string, token: string, data: Record<string, unknown>) {
    return this.request.put(`${API_BASE}${path}`, {
      headers: { Authorization: `Bearer ${token}` },
      data,
    });
  }

  async deleteWithAuth(path: string, token: string) {
    return this.request.delete(`${API_BASE}${path}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
  }
}
