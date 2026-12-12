import type { NextConfig } from "next";

const config: NextConfig = {
  // static export so the whole thing can be served from anywhere,
  // including GitHub Pages, with no server
  output: "export",
  trailingSlash: true,
  // GitHub Pages serves a project site under /<repo>/. Unset locally, so
  // `python -m http.server --directory web/out` still serves at the root.
  basePath: process.env.PAGES_BASE_PATH || "",
  // for plain <a> links to static files (the trainer), which next/link can't route
  env: { NEXT_PUBLIC_BASE_PATH: process.env.PAGES_BASE_PATH || "" },
  images: { unoptimized: true },
};

export default config;
