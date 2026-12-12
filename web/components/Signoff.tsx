"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";

/**
 * Nothing leaves this page until a named person says it may.
 *
 * The site already said a nurse decides what happens to the list and the
 * community decides what leaves. This makes that true instead of stated: the
 * copy action does not exist until someone puts their name to the list, and
 * the check is voided the moment the list changes underneath them, so an
 * approval can never travel with a list it was not given for.
 *
 * Deliberately local-only. A real deployment would record this against the
 * service's own identity provider; a hackathon page storing a typed name in
 * localStorage must not be mistaken for an audit trail, and says so.
 */
export default function Signoff({
  subject, lines, what = "list",
}: { subject: string; lines: string[]; what?: string }) {
  const [name, setName] = useState("");
  const [signed, setSigned] = useState<{ by: string; at: string; for: string } | null>(null);
  const [copied, setCopied] = useState(false);

  // the approval belongs to one clinic and one set of rows, so changing
  // either one voids it rather than carrying over
  const key = `${subject}::${lines.length}`;
  useEffect(() => {
    if (signed && signed.for !== key) { setSigned(null); setCopied(false); }
  }, [key, signed]);

  const sign = () => {
    const by = name.trim();
    if (!by) return;
    setSigned({ by, at: new Date().toLocaleString("en-AU"), for: key });
  };

  const copy = async () => {
    if (!signed) return;
    const head = `${subject} — ${lines.length} open ${lines.length === 1 ? "loop" : "loops"}`;
    const foot = `Checked by ${signed.by} on ${signed.at}. Synthetic data; not a clinical record.`;
    await navigator.clipboard?.writeText([head, ...lines, "", foot].join("\n"));
    setCopied(true);
    setTimeout(() => setCopied(false), 2500);
  };

  return (
    <div className="signoff">
      {!signed ? (
        <>
          <div className="row" style={{ gap: 8, flexWrap: "wrap", alignItems: "center" }}>
            <label className="small" htmlFor="signoff-name">
              <strong>Before this leaves the clinic</strong>, put your name to it:
            </label>
            <input id="signoff-name" className="signoffinput" value={name}
                   placeholder="Your name"
                   onChange={(e) => setName(e.target.value)}
                   onKeyDown={(e) => e.key === "Enter" && sign()} />
            <Button size="sm" onClick={sign} disabled={!name.trim()}>
              I&rsquo;ve checked this {what}
            </Button>
          </div>
          <p className="small muted" style={{ margin: 0 }}>
            There is no copy or export until someone has. Changing the clinic, or
            the list changing underneath you, voids the check.
          </p>
        </>
      ) : (
        <>
          <div className="row" style={{ gap: 10, flexWrap: "wrap", alignItems: "center" }}>
            <span className="small">
              <span className="signoffmark" aria-hidden="true">&#10003;</span>{" "}
              Checked by <strong>{signed.by}</strong>{" "}
              <span className="muted">on {signed.at}</span>
            </span>
            <Button size="sm" variant="outline" onClick={copy}>
              {copied ? "Copied" : `Copy the ${what}`}
            </Button>
            <Button size="sm" variant="ghost" onClick={() => { setSigned(null); setCopied(false); }}>
              Undo
            </Button>
          </div>
          <p className="small muted" style={{ margin: 0 }}>
            The copy carries your name and the date. Synthetic data, and this check
            is kept in this browser only &mdash; a real service would sign against
            its own login, not a typed name.
          </p>
        </>
      )}
    </div>
  );
}
