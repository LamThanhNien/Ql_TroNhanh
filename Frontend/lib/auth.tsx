"use client";

import {
  createContext,
  useContext,
  useEffect,
  useState,
  ReactNode,
} from "react";
import { authApi, setAccessToken } from "./api";
import { CurrentUser, LoginRequest } from "@/types";

interface ImpersonateInfo {
  landlordId: number;
  sessionId: string;
}

interface AuthContextType {
  user: CurrentUser | null;
  loading: boolean;
  login: (credentials: LoginRequest) => Promise<void>;
  logout: () => Promise<void>;
  clearMustChangePassword: () => Promise<void>;
  isAdmin: () => boolean;
  isLandlord: () => boolean;
  isTenant: () => boolean;
  hasRole: (...roles: number[]) => boolean;
  impersonate: ImpersonateInfo | null;
  setImpersonateToken: (token: string, info: ImpersonateInfo) => void;
  exitImpersonate: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | null>(null);

function _decodeJwtPayload(token: string): Record<string, unknown> | null {
  try {
    const parts = token.split(".");
    if (parts.length !== 3) return null;
    const payload = JSON.parse(atob(parts[1].replace(/-/g, "+").replace(/_/g, "/")));
    return payload as Record<string, unknown>;
  } catch {
    return null;
  }
}

function _readImpersonateFromToken(token: string | null): ImpersonateInfo | null {
  if (!token) return null;
  const claims = _decodeJwtPayload(token);
  if (!claims) return null;
  const landlordId = claims["impersonate_landlord_id"];
  const sessionId = claims["impersonate_session_id"];
  if (typeof landlordId === "number" && typeof sessionId === "string") {
    return { landlordId, sessionId };
  }
  return null;
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<CurrentUser | null>(null);
  const [loading, setLoading] = useState(true);
  const [impersonate, setImpersonate] = useState<ImpersonateInfo | null>(null);

  useEffect(() => {
    let active = true;

    const bootstrapAuth = async () => {
      const stored = sessionStorage.getItem("user");
      try {
        if (stored) {
          const parsedUser = JSON.parse(stored) as CurrentUser;
          if (active) {
            setUser(parsedUser);
          }

          const refreshResponse = await authApi.refresh();
          const refreshData = refreshResponse.data.data as { access_token: string };
          setAccessToken(refreshData.access_token);
          setImpersonate(_readImpersonateFromToken(refreshData.access_token));

          const meResponse = await authApi.me();
          const freshUser = meResponse.data.data as CurrentUser;
          sessionStorage.setItem("user", JSON.stringify(freshUser));
          if (active) {
            setUser(freshUser);
          }
        } else {
          setAccessToken(null);
        }
      } catch {
        setAccessToken(null);
        sessionStorage.removeItem("user");
        if (active) {
          setUser(null);
          setImpersonate(null);
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    };

    void bootstrapAuth();
    return () => {
      active = false;
    };
  }, []);

  const login = async (credentials: LoginRequest) => {
    const response = await authApi.login(
      credentials.username,
      credentials.password
    );
    const tokenData = response.data.data as {
      access_token: string;
      user: CurrentUser;
    };
    setAccessToken(tokenData.access_token);
    sessionStorage.setItem("user", JSON.stringify(tokenData.user));
    setUser(tokenData.user);
    setImpersonate(_readImpersonateFromToken(tokenData.access_token));
  };

  const logout = async () => {
    try {
      await authApi.logout();
    } catch {
      // ignore logout errors
    }
    setAccessToken(null);
    sessionStorage.removeItem("user");
    setUser(null);
    setImpersonate(null);
  };

  const clearMustChangePassword = async () => {
    if (!user) return;
    try {
      const res = await authApi.me();
      const fresh = res.data.data as CurrentUser;
      sessionStorage.setItem("user", JSON.stringify(fresh));
      setUser(fresh);
    } catch {
      const updated = { ...user, must_change_password: 0 };
      sessionStorage.setItem("user", JSON.stringify(updated));
      setUser(updated);
    }
  };

  const setImpersonateToken = (token: string, info: ImpersonateInfo) => {
    setAccessToken(token);
    setImpersonate(info);
  };

  const exitImpersonate = async () => {
    try {
      const { data } = await (await import("./api")).api.post(
        "/admin/impersonate/exit"
      );
      const token = data?.data?.access_token ?? data?.access_token;
      if (token) {
        setAccessToken(token);
      }
      setImpersonate(null);
    } catch {
      setImpersonate(null);
    }
  };

  const isAdmin = () => user?.role === 0;
  const isLandlord = () => user?.role === 1;
  const isTenant = () => user?.role === 2;
  const hasRole = (...roles: number[]) =>
    user !== null && roles.includes(user.role);

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        login,
        logout,
        clearMustChangePassword,
        isAdmin,
        isLandlord,
        isTenant,
        hasRole,
        impersonate,
        setImpersonateToken,
        exitImpersonate,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextType {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
