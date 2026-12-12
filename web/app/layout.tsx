import type { Metadata } from "next";
import "./globals.css";
import Nav from "@/components/Nav";

export const metadata: Metadata = {
  title: "Strep A Atlas",
  description:
    "Where Strep A is being found across remote Australian communities, how fast results come back, and which patterns in the data are real. Built on a synthetic dataset.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en-AU">
      <body>
        <Nav />
        <main className="shell">{children}</main>
        <footer className="shell small muted" style={{ paddingTop: 0 }}>
          <hr style={{ border: 0, borderTop: "1px solid var(--ring)", margin: "0 0 16px" }} />
          <p style={{ maxWidth: "80ch" }}>
            <strong>Every record in this dataset is synthetic.</strong> Community
            names, locations, clinics, devices and staff logins are invented by a
            script. Nothing here describes a real person or place, and no figure
            should be read as a statement about any real community.
          </p>
          <p style={{ maxWidth: "80ch", marginTop: 8 }}>
            Built for Hack for Hearts, the SToPPING ARF challenge. In real life,
            Aboriginal and Torres Strait Islander data is governed by the
            communities it comes from — see the{" "}
            <a href="https://www.maiamnayriwingara.org/mnw-principles" target="_blank" rel="noopener">
              Maiam nayri Wingara principles
            </a>{" "}
            and the CARE principles. Map tiles &copy;{" "}
            <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">
              OpenStreetMap
            </a>{" "}
            contributors.
          </p>
        </footer>
      </body>
    </html>
  );
}
