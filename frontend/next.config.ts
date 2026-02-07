import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Enable standalone output for Docker containerization
  // This creates a minimal production build with only necessary files
  output: 'standalone',

  // Additional optimizations for production
  poweredByHeader: false,
  compress: true,
};

export default nextConfig;
