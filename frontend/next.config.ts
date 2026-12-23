import type { NextConfig } from "next";

const isProd = process.env.NODE_ENV === "production";

const nextConfig: NextConfig = {
  output: isProd ? "export" : undefined,
  basePath: isProd ? (process.env.NEXT_PUBLIC_BASE_PATH || "") : "",
  ...(!isProd && { cacheComponents: true, partialPrefetching: true }),
  ...(!isProd && {
    async rewrites() {
      return [
        { source: "/api/:path*", destination: "http://127.0.0.1:8000/:path*" },
      ];
    },
  }),
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
