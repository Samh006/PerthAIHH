import ClinicWorkspace from "@/components/ClinicWorkspace";
import "./clinic.css";

export const metadata = { title: "My clinic · Strep A Atlas" };

export default function ClinicPage() {
  return (
    <div className="stack" style={{ paddingTop: 26, gap: 18 }}>
      <section className="stack" style={{ gap: 6 }}>
        <div className="eyebrow">For the clinic nurse, on Monday</div>
        <h1>My clinic</h1>
        <p className="muted" style={{ margin: 0 }}>
          Who still needs a call, what next month needs, and how testing is tracking.
        </p>
      </section>
      <ClinicWorkspace />
    </div>
  );
}
