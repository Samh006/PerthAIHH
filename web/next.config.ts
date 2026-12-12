import type { NextConfig } from "next";

const config: NextConfig = {
  // static export so the whole thing can be served from anywhere,
  // including GitHub Pages, with no server
  output: "export",
  trailingSlash: true,
  // GitHub Pages serves a project site under /<repo>/. Unset locally, so
  // `python -m http.server --directory web/out` still serves at the root.
  basePath: process.env.PAGES_BASE_PATH || "",
  images: { unoptimized: true },
};

export default config;
