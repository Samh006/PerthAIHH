import type { NextConfig } from "next";

const config: NextConfig = {
  // static export so the whole thing can be served from anywhere,
  // including GitHub Pages, with no server
  output: "export",
  trailingSlash: true,
  images: { unoptimized: true },
};

export default config;
