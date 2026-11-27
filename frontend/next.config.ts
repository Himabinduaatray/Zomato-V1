import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Allow opening the app via http://127.0.0.1:3000 in dev
  // (otherwise /_next/* assets & HMR are blocked and the UI looks non-interactive).
  allowedDevOrigins: ["127.0.0.1", "localhost"],
  images: {
    remotePatterns: [
      {
        protocol: "https",
        hostname: "images.unsplash.com",
      },
    ],
  },
};

export default nextConfig;
