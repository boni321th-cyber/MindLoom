import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone",
  poweredByHeader: false,
  // Keep the existing Vercel variable name. This value is a Supabase
  // publishable key (safe for browser use), not a secret/service-role key.
  // Next.js substitutes this public build-time value into the client bundle.
  env: {
    // The project URL is public configuration. Keep an environment override,
    // while providing the current project URL so deployments only need the
    // publishable key configured explicitly.
    NEXT_PUBLIC_SUPABASE_URL:
      process.env.NEXT_PUBLIC_SUPABASE_URL ??
      process.env.SUPABASE_URL ??
      "https://qegzcuofhstbywalmvxw.supabase.co",
    NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY:
      process.env.NEXT_SUPABASE_PUBLISHABLE_KEY ??
      process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY,
  },
};

export default nextConfig;
