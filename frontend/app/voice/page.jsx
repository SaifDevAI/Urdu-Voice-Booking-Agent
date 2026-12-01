"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import CallLogCard from "../../components/CallLogCard";
import Card from "../../components/Card";
import Loader from "../../components/Loader";
import { useAuth } from "../../hooks/useAuth";
import { API_BASE_URL } from "../../lib/api";

export default function VoicePage() {
  const { token, loading: authLoading, authFetch } = useAuth({
    redirectIfUnauth: true,
  });

  const mediaRecorderRef = useRef(null);
  const chunksRef = useRef([]);

  const [recording, setRecording] = useState(false);
  const [processingVoice, setProcessingVoice] = useState(false);
  const [voiceError, setVoiceError] = useState("");
  const [voiceResult, setVoiceResult] = useState(null);
  const [audioPlayUrl, setAudioPlayUrl] = useState("");

  // Text-chat fallback using the same Gemini intent + booking agent
  const [chatText, setChatText] = useState("");
  const [chatBusy, setChatBusy] = useState(false);
  const [chatError, setChatError] = useState("");
  const [chatResult, setChatResult] = useState(null);

  const [calls, setCalls] = useState([]);
  const [callsLoading, setCallsLoading] = useState(true);

  const loadCalls = useCallback(async () => {
    if (!token) return;
    setCallsLoading(true);
    try {
      const data = await authFetch("/voice/calls?limit=10&skip=0");
      setCalls(data.items || []);
    } catch {
      // Errors handled gracefully
    } finally {
      setCallsLoading(false);
    }
  }, [token, authFetch]);

  useEffect(() => {
    loadCalls();
  }, [loadCalls]);

  async function fetchAudioBlobUrl(path) {
    const activeToken = token || localStorage.getItem("uvba_token");
    const resp = await fetch(`${API_BASE_URL}${path}`, {
      headers: { Authorization: `Bearer ${activeToken}` },
    });
    if (!resp.ok) return "";
    const blob = await resp.blob();
    return URL.createObjectURL(blob);
  }

  async function sendAudioBlob(blob, filename) {
    setProcessingVoice(true);
    setVoiceError("");
    setVoiceResult(null);
    setAudioPlayUrl("");

    try {
      const form = new FormData();
      form.append("file", blob, filename);
      const data = await authFetch("/voice/call", {
        method: "POST",
        body: form,
      });
      setVoiceResult(data);
      if (data.audio_url) {
        const objectUrl = await fetchAudioBlobUrl(data.audio_url);
        setAudioPlayUrl(objectUrl);
      }
      await loadCalls();
    } catch (err) {
      setVoiceError(err.message || "Voice call failed.");
    } finally {
      setProcessingVoice(false);
    }
  }

  async function startRecording() {
    setVoiceError("");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      chunksRef.current = [];

      recorder.ondataavailable = (ev) => {
        if (ev.data.size > 0) chunksRef.current.push(ev.data);
      };

      recorder.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        const blob = new Blob(chunksRef.current, { type: "audio/webm" });
        await sendAudioBlob(blob, "mic-recording.webm");
      };

      mediaRecorderRef.current = recorder;
      recorder.start();
      setRecording(true);
    } catch (err) {
      setVoiceError(`Microphone access error: ${err.message}`);
    }
  }

  function stopRecording() {
    if (mediaRecorderRef.current && recording) {
      mediaRecorderRef.current.stop();
      setRecording(false);
    }
  }

  async function handleFileUpload(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    await sendAudioBlob(file, file.name);
  }

  async function handleChatSubmit(e) {
    e.preventDefault();
    if (!chatText.trim()) return;
    setChatBusy(true);
    setChatError("");
    setChatResult(null);

    try {
      const data = await authFetch("/predict", {
        method: "POST",
        body: JSON.stringify({ text: chatText.trim(), auto_book: true }),
      });
      setChatResult(data);
    } catch (err) {
      setChatError(err.message || "Text agent request failed.");
    } finally {
      setChatBusy(false);
    }
  }

  async function handleSpeakReply(text) {
    setChatError("");
    try {
      const activeToken = token || localStorage.getItem("uvba_token");
      const resp = await fetch(`${API_BASE_URL}/voice/speak`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${activeToken}`,
        },
        body: JSON.stringify({ text }),
      });
      if (!resp.ok) {
        const errBody = await resp.json().catch(() => ({}));
        throw new Error(errBody.detail || "TTS request failed.");
      }
      const blob = await resp.blob();
      setAudioPlayUrl(URL.createObjectURL(blob));
    } catch (err) {
      setChatError(err.message || "Could not synthesize Urdu speech.");
    }
  }

  if (authLoading || !token) {
    return <Loader text="Checking authentication..." />;
  }

  return (
    <div className="stack">
      <h1>Urdu Voice Agent &amp; Text-Chat Fallback</h1>

      <div className="grid-2">
        <Card
          title="Voice Call Simulator"
          subtitle="Mic / Audio Upload -> ElevenLabs Scribe STT -> Gemini -> Booking -> ElevenLabs TTS"
        >
          <div className="stack">
            <div className="row">
              {!recording ? (
                <button
                  type="button"
                  className="btn"
                  onClick={startRecording}
                  disabled={processingVoice}
                >
                  Record Microphone
                </button>
              ) : (
                <button type="button" className="btn btn-danger" onClick={stopRecording}>
                  Stop &amp; Send Call
                </button>
              )}

              <label className="btn btn-secondary" style={{ cursor: "pointer" }}>
                Upload Audio File
                <input
                  type="file"
                  accept="audio/*"
                  onChange={handleFileUpload}
                  style={{ display: "none" }}
                />
              </label>
            </div>

            {processingVoice && <Loader text="Processing STT -> Intent -> TTS..." />}
            {voiceError && <div className="alert alert-error">{voiceError}</div>}

            {voiceResult && (
              <div className="alert alert-success stack">
                <p>
                  <strong>Transcript:</strong> {voiceResult.transcript}
                </p>
                <p>
                  <strong>Intent:</strong>{" "}
                  <span className="badge">{voiceResult.intent}</span> |{" "}
                  <strong>Confidence:</strong> {voiceResult.confidence}
                </p>
                <p className="urdu-text">{voiceResult.reply_text}</p>
                {voiceResult.booking && (
                  <p>
                    <strong>Booking Created:</strong> {voiceResult.booking.service} on{" "}
                    {voiceResult.booking.date} at {voiceResult.booking.time}
                  </p>
                )}
              </div>
            )}

            {audioPlayUrl && (
              <div>
                <p className="card-subtitle" style={{ marginBottom: 6 }}>
                  Agent Urdu TTS Playback:
                </p>
                <audio controls src={audioPlayUrl} style={{ width: "100%" }} />
              </div>
            )}
          </div>
        </Card>

        <Card
          title="Text-Chat Fallback (Same Agent)"
          subtitle="Works with Gemini even when ElevenLabs voice keys are not configured"
        >
          <form onSubmit={handleChatSubmit} className="stack">
            <textarea
              className="form-textarea"
              rows={3}
              value={chatText}
              onChange={(e) => setChatText(e.target.value)}
              placeholder="Type Urdu or Roman Urdu: e.g., Mujhe 2026-12-05 ko 16:00 par haircut book kar dein"
            />
            <button type="submit" className="btn" disabled={chatBusy}>
              {chatBusy ? "Thinking..." : "Send to Urdu Agent"}
            </button>
          </form>

          {chatError && (
            <div className="alert alert-error" style={{ marginTop: 12 }}>
              {chatError}
            </div>
          )}

          {chatResult && (
            <div className="alert" style={{ marginTop: 12 }}>
              <p>
                <strong>Intent:</strong> <span className="badge">{chatResult.intent}</span>{" "}
                | <strong>Confidence:</strong> {chatResult.confidence}
              </p>
              <p className="urdu-text" style={{ marginTop: 8 }}>
                {chatResult.reply_text}
              </p>
              {chatResult.booking && (
                <p style={{ marginTop: 6 }}>
                  <strong>Booking Status:</strong> {chatResult.booking.status} (
                  {chatResult.booking.date} {chatResult.booking.time})
                </p>
              )}
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                style={{ marginTop: 10 }}
                onClick={() => handleSpeakReply(chatResult.reply_text)}
              >
                Speak Reply (TTS)
              </button>
            </div>
          )}
        </Card>
      </div>

      <Card title="Recent Voice Call History" subtitle="Fetched from GET /voice/calls">
        {callsLoading ? (
          <Loader text="Loading call history..." />
        ) : calls.length === 0 ? (
          <div className="alert">No calls logged yet.</div>
        ) : (
          <div className="stack">
            {calls.map((call) => (
              <CallLogCard key={call.id} call={call} />
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
