"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import BookingCard from "../../components/BookingCard";
import CallLogCard from "../../components/CallLogCard";
import Card from "../../components/Card";
import Loader from "../../components/Loader";
import { useAuth } from "../../hooks/useAuth";

export default function DashboardPage() {
  const { token, user, loading: authLoading, authFetch } = useAuth({
    redirectIfUnauth: true,
  });

  const [bookings, setBookings] = useState([]);
  const [totalBookings, setTotalBookings] = useState(0);
  const [calls, setCalls] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [quickText, setQuickText] = useState("");
  const [predicting, setPredicting] = useState(false);
  const [prediction, setPrediction] = useState(null);
  const [predictError, setPredictError] = useState("");

  useEffect(() => {
    if (!token) return;
    let active = true;

    async function loadDashboard() {
      setLoading(true);
      setError("");
      try {
        const [bookingRes, callRes] = await Promise.all([
          authFetch("/bookings?limit=5&skip=0"),
          authFetch("/voice/calls?limit=5&skip=0"),
        ]);
        if (!active) return;
        setBookings(bookingRes.items || []);
        setTotalBookings(bookingRes.total || 0);
        setCalls(callRes.items || []);
      } catch (err) {
        if (!active) return;
        setError(err.message || "Failed to load dashboard data.");
      } finally {
        if (active) setLoading(false);
      }
    }

    loadDashboard();
    return () => {
      active = false;
    };
  }, [token, authFetch]);

  async function handleQuickPredict(e) {
    e.preventDefault();
    if (!quickText.trim()) return;
    setPredicting(true);
    setPredictError("");
    setPrediction(null);
    try {
      const res = await authFetch("/predict", {
        method: "POST",
        body: JSON.stringify({ text: quickText.trim() }),
      });
      setPrediction(res);
    } catch (err) {
      setPredictError(err.message || "Prediction failed.");
    } finally {
      setPredicting(false);
    }
  }

  if (authLoading || !token) {
    return <Loader text="Checking authentication..." />;
  }

  const todayIso = new Date().toISOString().slice(0, 10);
  const bookingsToday = bookings.filter((b) => b.date === todayIso).length;
  const callsToday = calls.filter(
    (c) => c.created_at && String(c.created_at).slice(0, 10) === todayIso
  ).length;

  return (
    <div className="stack">
      <div className="space-between">
        <div>
          <h1>Clinic &amp; Salon Dashboard</h1>
          <p className="card-subtitle">
            Welcome, {user?.name || "User"} ({user?.role || "user"})
          </p>
        </div>
        <Link href="/voice" className="btn">
          Test the Voice Agent
        </Link>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="grid-3">
        <Card title="Total Bookings">
          <div className="stat-value">{totalBookings}</div>
        </Card>
        <Card title="Today's Bookings">
          <div className="stat-value">{bookingsToday}</div>
        </Card>
        <Card title="Calls Today">
          <div className="stat-value">{callsToday}</div>
        </Card>
      </div>

      <div className="grid-2">
        <Card
          title="Quick AI Intent Test"
          subtitle="Send Urdu script, Roman Urdu, or mixed text to POST /predict"
        >
          <form onSubmit={handleQuickPredict} className="stack">
            <textarea
              className="form-textarea"
              rows={3}
              value={quickText}
              onChange={(e) => setQuickText(e.target.value)}
              placeholder="e.g., Mujhe kal 4 baje facial book karna hai"
            />
            <div className="row">
              <button type="submit" className="btn" disabled={predicting}>
                {predicting ? "Predicting..." : "Predict Intent"}
              </button>
              <Link href="/voice" className="btn btn-secondary">
                Open Full Voice &amp; Chat Demo
              </Link>
            </div>
          </form>

          {predictError && (
            <div className="alert alert-error" style={{ marginTop: 12 }}>
              {predictError}
            </div>
          )}

          {prediction && (
            <div className="alert" style={{ marginTop: 12 }}>
              <p>
                <strong>Intent:</strong> <span className="badge">{prediction.intent}</span>{" "}
                | <strong>Confidence:</strong> {prediction.confidence} (
                {prediction.confidence_source})
              </p>
              <p className="urdu-text" style={{ marginTop: 8 }}>
                {prediction.reply_text}
              </p>
            </div>
          )}
        </Card>

        <Card
          title="Test the Voice Agent"
          subtitle="Record mic audio, run ElevenLabs STT + Gemini + TTS, or use text fallback"
        >
          <p>
            Launch the interactive Urdu voice call simulator to test real speech
            recognition, booking slot extraction, and Urdu audio playback.
          </p>
          <div className="row" style={{ marginTop: 16 }}>
            <Link href="/voice" className="btn">
              Go to /voice
            </Link>
            <Link href="/bookings" className="btn btn-secondary">
              Manage Bookings
            </Link>
            <Link href="/metrics" className="btn btn-secondary">
              View Evaluation Metrics
            </Link>
          </div>
        </Card>
      </div>

      {loading ? (
        <Loader text="Loading recent bookings and call logs..." />
      ) : (
        <div className="grid-2">
          <Card
            title="Recent Bookings"
            actions={
              <Link href="/bookings" className="btn btn-secondary btn-sm">
                View All
              </Link>
            }
          >
            {bookings.length === 0 ? (
              <div className="alert">No bookings found yet.</div>
            ) : (
              <div className="stack">
                {bookings.map((b) => (
                  <BookingCard key={b.id} booking={b} />
                ))}
              </div>
            )}
          </Card>

          <Card
            title="Recent Call Logs"
            actions={
              <Link href="/voice" className="btn btn-secondary btn-sm">
                Voice Page
              </Link>
            }
          >
            {calls.length === 0 ? (
              <div className="alert">No call logs recorded yet.</div>
            ) : (
              <div className="stack">
                {calls.map((c) => (
                  <CallLogCard key={c.id} call={c} />
                ))}
              </div>
            )}
          </Card>
        </div>
      )}
    </div>
  );
}
