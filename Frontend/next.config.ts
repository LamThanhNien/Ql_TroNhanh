import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  async rewrites() {
    // In dev, the API typically runs on localhost:8001.
    // In Docker/Dokploy, set INTERNAL_API_URL=http://main-backend:8001 (or your backend service name).
    const apiBase = process.env.INTERNAL_API_URL ?? "http://127.0.0.1:8001";
    return [
      {
        source: "/api/v1/:path*",
        destination: `${apiBase}/api/v1/:path*`,
      },
    ];
  },
};

export default nextConfig;
