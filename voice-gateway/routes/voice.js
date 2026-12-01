const express = require("express");
const multer = require("multer");

const router = express.Router();
const upload = multer({ storage: multer.memoryStorage() });

function getBackendConfig() {
  return {
    backendUrl: (process.env.BACKEND_URL || "http://localhost:8000").replace(/\/$/, ""),
    serviceToken: process.env.SERVICE_TOKEN || "",
  };
}

/**
 * POST /voice/webhook
 * Receives either multipart audio (`file`) or JSON transcript payload from ElevenLabs/caller,
 * forwards to FastAPI /voice/call or /predict + /bookings with X-Service-Token, and returns result.
 */
router.post("/webhook", upload.single("file"), async (req, res) => {
  const { backendUrl, serviceToken } = getBackendConfig();
  const headers = { "X-Service-Token": serviceToken };

  try {
    // Path A: Audio stream / file upload -> forward to FastAPI /voice/call
    if (req.file) {
      const form = new FormData();
      const blob = new Blob([req.file.buffer], {
        type: req.file.mimetype || "audio/webm",
      });
      form.append("file", blob, req.file.originalname || "stream.webm");

      const upstream = await fetch(`${backendUrl}/voice/call`, {
        method: "POST",
        headers,
        body: form,
      });
      const payload = await upstream.json().catch(() => ({}));
      if (!upstream.ok) {
        return res.status(upstream.status).json(payload);
      }

      return res.json({
        ...payload,
        audio_url: payload.audio_url ? `${backendUrl}${payload.audio_url}` : null,
      });
    }

    // Path B: JSON webhook payload -> forward to FastAPI /predict (+ /bookings if needed)
    const text = (req.body.transcript || req.body.text || "").trim();
    if (!text) {
      return res.status(400).json({
        detail: "Provide either multipart `file` audio or JSON `transcript` / `text`.",
      });
    }

    const predictResp = await fetch(`${backendUrl}/predict`, {
      method: "POST",
      headers: { ...headers, "Content-Type": "application/json" },
      body: JSON.stringify({
        text,
        language: req.body.language || null,
        auto_book: true,
      }),
    });
    const predictData = await predictResp.json().catch(() => ({}));
    if (!predictResp.ok) {
      return res.status(predictResp.status).json(predictData);
    }

    let booking = predictData.booking || null;
    const slots = predictData.slots || {};

    // Explicit booking forwarding when webhook provides caller metadata alongside slots
    if (
      !booking &&
      predictData.intent === "book" &&
      slots.service &&
      slots.date &&
      slots.time &&
      req.body.caller_phone
    ) {
      const bookResp = await fetch(`${backendUrl}/bookings`, {
        method: "POST",
        headers: { ...headers, "Content-Type": "application/json" },
        body: JSON.stringify({
          customer_name: req.body.caller_name || slots.customer_name || "Voice Caller",
          phone: req.body.caller_phone,
          service: slots.service,
          date: slots.date,
          time: slots.time,
          notes: "Created via voice-gateway webhook",
        }),
      });
      if (bookResp.ok) {
        booking = await bookResp.json();
      }
    }

    return res.json({
      intent: predictData.intent,
      confidence: predictData.confidence,
      slots,
      reply_text: predictData.reply_text,
      booking,
      audio_url: `${backendUrl}/voice/speak`,
    });
  } catch (err) {
    return res.status(502).json({
      detail: `Failed to reach FastAPI backend at ${backendUrl}: ${err.message}`,
    });
  }
});

module.exports = router;
