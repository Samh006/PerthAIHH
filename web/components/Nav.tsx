"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const PAGES = [
  { href: "/", label: "Map" },
  { href: "/clinic", label: "My clinic" },
  { href: "/presentation", label: "What it looks like" },
  { href: "/rollout", label: "Did testing help" },
  { href: "/loop", label: "Close the loop" },
  { href: "/forecast", label: "Forecasting" },
  { href: "/catalogue", label: "Every field" },
  { href: "/audit", label: "Signal & noise" },
];

/** `/loop/` and `/loop` are the same page: the export sets trailingSlash. */
const norm = (p: string) => (p !== "/" && p.endsWith("/") ? p.slice(0, -1) : p);

export default function Nav() {
  const path = norm(usePathname());
  return (
    <header className="topbar">
      <div className="inner">
        <div className="brand">Strep A Atlas <span>· synthetic</span></div>
        <nav className="navlinks" aria-label="Sections">
          {PAGES.map((p) => (
            <Link key={p.href} href={p.href}
                  aria-current={path === norm(p.href) ? "page" : undefined}>
              {p.label}
            </Link>
          ))}
          {/* a static page, not a Next route, so a plain link with the base path */}
          <a href={`${process.env.NEXT_PUBLIC_BASE_PATH ?? ""}/trainer/`}>Trainer</a>
          <a href={`${process.env.NEXT_PUBLIC_BASE_PATH ?? ""}/simulation/`}>Simulation (concept)</a>
        </nav>
      </div>
    </header>
  );
}
