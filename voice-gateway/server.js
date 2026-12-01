const path = require("path");
const dotenv = require("dotenv");
const express = require("express");
const cors = require("cors");

// Load root .env first, then local .env if present.
dotenv.config({ path: path.resolve(__dirname, "../.env") });
dotenv.config({ path: path.resolve(__dirname, ".env") });

const voiceRouter = require("./routes/voice");

const app = express();
const PORT = Number(process.env.PORT || 4000);
const FRONTEND_ORIGIN = process.env.FRONTEND_ORIGIN || "http://localhost:3000";
const BACKEND_URL = process.env.BACKEND_URL || "http://localhost:8000";

app.use(cors({ origin: FRONTEND_ORIGIN }));
app.use(express.json({ limit: "2mb" }));

app.get("/health", (_req, res) => {
  res.json({
    status: "ok",
    service: "voice-gateway",
    port: PORT,
    backend_url: BACKEND_URL,
  });
});

app.use("/voice", voiceRouter);

app.use((err, _req, res, _next) => {
  console.error("Gateway error:", err.message);
  res.status(err.status || 500).json({
    detail: err.message || "Voice gateway error",
  });
});

if (require.main === module) {
  app.listen(PORT, () => {
    console.log(`Voice gateway listening on http://localhost:${PORT}`);
  });
}

module.exports = app;
