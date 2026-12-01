# Urdu Voice Booking Agent — AI-Powered Full-Stack Web Application

**Course:** Web Engineering & AI, BSAI-F24-A  
**Instructors:** Mr. Ammar Khan & Mr. Muhammad Abdullah  
**Business Demo:** Clinic & Salon Appointment Receptionist (Pakistan)

## Group Members

| Name | Registration ID | Role |
|---|---|---|
| Muhammad Saif ur Rehman | 249545 | Full-Stack, Pipeline & Voice Integration |
| [Member 2 Name] | [Reg ID] | [Assigned Role] |
| [Member 3 Name] | [Reg ID] | [Assigned Role] |

---

## Problem Description

Small clinics and salons in Pakistan receive most appointment inquiries over phone calls and WhatsApp voice notes in Urdu script, Roman Urdu, or mixed Urdu-English (e.g., *"Mujhe kal 4 baje facial book karna hai"*). This boilerplate provides a full-stack skeleton where callers interact via voice or text fallback:

1. **Voice / Text Input:** Browser microphone capture or audio upload (`POST /voice/call`), Express voice webhook gateway (`POST /voice/webhook`), or text-chat fallback (`POST /predict`).
2. **Speech-to-Text & Text-to-Speech:** ElevenLabs Scribe (`urd`) and ElevenLabs Multilingual v2/v3 (`mp3_44100_128`).
3. **NLU & Urdu Replies:** Google Gemini API classifies 6 intents (`book`, `cancel`, `reschedule`, `faq`, `price`, `hours`), extracts slots (`customer_name`, `phone`, `service`, `date`, `time`), and responds in **Urdu script** so TTS pronounces replies naturally.
4. **Live Dashboard & CRUD:** Next.js 15 App Router dashboard, appointments CRUD, evaluation metrics charts, and MongoDB persistence.

> **AI & Evaluation Acknowledgement:**  
> AI-assisted boilerplate, APIs used: ElevenLabs (TTS/STT), Google Gemini (LLM), pre-trained models only, no custom model trained. Evaluation metrics computed by our own code in `evaluate.py`.

---

## Repository Architecture

```text
urdu-voice-booking-agent/
├── frontend/        # Next.js 15.5 (App Router, React 19, plain CSS, Recharts) — port 3000
├── backend/         # FastAPI + Motor (MongoDB) + 5-stage AI pipeline          — port 8000
├── voice-gateway/   # Node 20 + Express webhook forwarding to FastAPI           — port 4000
├── docker-compose.yml
├── .env.example
└── README.md
```

Backend layers: `routes/ -> services/ -> repositories/ -> models/ & schemas/`.  
Pipeline stages: `gather.py -> clean.py -> features.py (fit on TRAIN ONLY) -> model.py -> evaluate.py`.

---

## Dataset Disclosure

- File: `backend/data/raw/urdu_booking_intents.csv` (1,200 rows, 200 per intent).
- Features (`6` columns): `utterance`, `intent`, `service`, `language`, `hour_of_day`, `utterance_length_chars`.
- **Source:** Synthetically generated Urdu, Roman Urdu, and mixed Urdu-English booking utterances for this course project, labelled by intent — to be replaced / extended with real collected utterances with instructor approval. (Not sourced from Kaggle.)

---

## Frontend Rendering Strategy

| Route | Strategy | Justification |
|---|---|---|
| `/` | SSG | Public landing page, static content, fastest load & SEO |
| `/docs` | SSG | Public pipeline and model accuracy documentation, rarely changes |
| `/leaderboard` | ISR (`revalidate = 60`) | Public evaluation summary refreshed periodically from backend |
| `/login`, `/register` | CSR | Interactive form validation and JWT auth |
| `/dashboard` | CSR (Protected) | Per-user live bookings/calls counts and quick inference |
| `/metrics` | CSR (Protected) | Live Recharts charts fetched after login with JWT |
| `/bookings` | CSR (Protected) | Per-user CRUD and filtered appointment list |
| `/voice` | CSR (Protected) | Browser mic recording, TTS playback, and text-chat fallback |
| `/settings` | CSR (Protected) | Session profile, API status, and admin role management |

---

## Environment Setup

1. Copy `.env.example` to `.env` (at repo root or `backend/.env`):
   ```bash
   cp .env.example .env
   ```
2. Set required secrets and API keys in `.env`:
   - `JWT_SECRET`: random secret string for signing JWT tokens.
   - `SERVICE_TOKEN`: shared secret between `voice-gateway` and FastAPI.
   - `GEMINI_API_KEY`: required for `/predict`, `/voice/call`, and `run_evaluation.py`.
   - `ELEVENLABS_API_KEY` and `ELEVENLABS_VOICE_ID`: required for `/voice/transcribe`, `/voice/speak`, and `/voice/call`. Without them, voice endpoints return `503 voice service not configured`.

---

## Setup & Run Steps

### 1. MongoDB (port 27017)
Use a local MongoDB service **or** optional Docker Compose:
```bash
docker-compose up -d
```

### 2. Backend (FastAPI — port 8000)
```bash
cd backend
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

# Generate dataset CSV (already committed) & seed demo users/bookings:
python scripts/seed_data.py

# Run held-out evaluation (requires GEMINI_API_KEY + MongoDB):
python scripts/run_evaluation.py

# Start FastAPI server:
uvicorn app.main:app --reload --port 8000
```
Seeded local demo accounts (for development only):
- Admin: `admin@clinic.pk` / `Admin1234`
- User: `user@clinic.pk` / `User1234`

### 3. Voice Gateway (Express — port 4000)
```bash
cd voice-gateway
npm install
node server.js
```

### 4. Frontend (Next.js — port 3000)
```bash
cd frontend
npm install
npm run dev
```

---

## API Verification (`curl` Examples)

```bash
# 1. Register a user
curl -X POST http://localhost:8000/register \
  -H "Content-Type: application/json" \
  -d '{"name":"Saif Demo","email":"saif.demo@clinic.pk","password":"Password1"}'

# 2. Obtain OAuth2 JWT token
curl -X POST http://localhost:8000/token \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=saif.demo@clinic.pk&password=Password1"

# 3. List bookings with JWT
curl http://localhost:8000/bookings \
  -H "Authorization: Bearer <YOUR_JWT_TOKEN>"

# 4. Predict Urdu intent (requires GEMINI_API_KEY)
curl -X POST http://localhost:8000/predict \
  -H "Authorization: Bearer <YOUR_JWT_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"text":"Mujhe kal 4 baje facial book karna hai"}'

# 5. Fetch stored evaluation metrics
curl http://localhost:8000/metrics \
  -H "Authorization: Bearer <YOUR_JWT_TOKEN>"

# 6. Voice gateway health check
curl http://localhost:4000/health
```

---

## Screenshots

### 1. Public Landing Page (`/`)
_Placeholder — add screenshot after UI polish._

### 2. Clinic Dashboard (`/dashboard`)
_Placeholder — add screenshot after running seed data._

### 3. Urdu Voice Agent & Text Fallback (`/voice`)
_Placeholder — add screenshot with live Urdu reply and TTS audio._

### 4. Evaluation Metrics Charts (`/metrics`)
_Placeholder — add screenshot after running `scripts/run_evaluation.py`._
