"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const PAGES = [
  { href: "/", label: "Map" },
  { href: "/presentation", label: "What it looks like" },
  { href: "/rollout", label: "Did testing help" },
  { href: "/loop", label: "Close the loop" },
  { href: "/catalogue", label: "Every field" },
  { href: "/audit", label: "Signal & noise" },
];

export default function Nav() {
  const path = usePathname();
  return (
    <header className="topbar">
      <div className="inner">
        <div className="brand">Strep A Atlas <span>· synthetic</span></div>
        <nav className="navlinks" aria-label="Sections">
          {PAGES.map((p) => (
            <Link key={p.href} href={p.href}
                  aria-current={path === p.href ? "page" : undefined}>
              {p.label}
            </Link>
          ))}
        </nav>
      </div>
    </header>
  );
}
