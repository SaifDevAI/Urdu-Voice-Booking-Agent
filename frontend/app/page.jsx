import Link from "next/link";
import Card from "../components/Card";

export const dynamic = "force-static";

export default function HomePage() {
  return (
    <div className="stack">
      <section className="hero">
        <h1>Urdu Voice Booking Agent</h1>
        <p>
          AI-powered clinic and salon receptionist for Pakistan. Callers speak or type in
          Urdu script, Roman Urdu, or mixed Urdu-English to book, reschedule, cancel, or
          ask FAQs.
        </p>
        <div className="row">
          <Link href="/login" className="btn">
            Open Workspace
          </Link>
          <Link href="/register" className="btn btn-secondary">
            Create Account
          </Link>
          <Link href="/docs" className="btn btn-secondary">
            Pipeline &amp; Accuracy Docs
          </Link>
        </div>
      </section>

      <div className="grid-3">
        <Card title="Voice STT + TTS" subtitle="ElevenLabs Scribe & Multilingual v2">
          <p>
            Transcribes Urdu speech via ElevenLabs Scribe and responds in natural Urdu
            script audio when API keys are configured in <code>.env</code>.
          </p>
        </Card>
        <Card title="Intent & Slot Filling" subtitle="Google Gemini API">
          <p>
            Extracts caller intent (<code>book</code>, <code>cancel</code>,{" "}
            <code>reschedule</code>, <code>faq</code>, <code>price</code>,{" "}
            <code>hours</code>) and booking slots without custom model training.
          </p>
        </Card>
        <Card title="Live Clinic Dashboard" subtitle="Next.js + FastAPI + MongoDB">
          <p>
            Tracks appointments, call logs, text-chat fallback, and evaluation metrics
            stored in MongoDB.
          </p>
        </Card>
      </div>

      <Card title="Supported Services & Sample Urdu Phrases">
        <div className="grid-2">
          <div>
            <p>
              <strong>Clinic / Salon Services:</strong> <code>cleaning</code>,{" "}
              <code>haircut</code>, <code>facial</code>, <code>dental_checkup</code>,{" "}
              <code>consultation</code>
            </p>
            <p className="card-subtitle" style={{ marginTop: 8 }}>
              Hours: 09:00 – 21:00 PKT
            </p>
          </div>
          <div>
            <p className="urdu-text">
              &ldquo;مجھے کل شام 5 بجے فیشل کی اپائنٹمنٹ بک کروانی ہے۔&rdquo;
            </p>
            <p className="card-subtitle" style={{ marginTop: 6 }}>
              &ldquo;Meri kal 3 baje wali haircut appointment cancel kar dein.&rdquo;
            </p>
          </div>
        </div>
      </Card>
    </div>
  );
}
