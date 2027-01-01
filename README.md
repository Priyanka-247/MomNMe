# MomNMe! — Intelligent Maternal & Newborn Healthcare Platform

**Every Stage. Every Moment. Every Mother.**

One unified, bilingual (**English & தமிழ்**) maternal and newborn healthcare platform supporting Indian women across:
1. **Before Pregnancy** — Menstrual cycle estimates, health goals, daily wellness & nutrition.
2. **During Pregnancy** — Week-by-week care, deterministic warning rules, weight/BP tracking, Indian regional nutrition, antenatal follow-ups & medical records.
3. **After Pregnancy** — Strictly separated mother recovery/mood/sleep/breastfeeding records alongside baby profiles, growth, feeding, sleep, diapers, Indian immunization schedule, milestones, baby names, original stories & cry observation guide.

---

## Architecture

- **Frontend (`frontend/`)**: React 19, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query, Recharts, i18next (EN/தமிழ்), Lucide React, Supabase JS SDK, Web Speech API (EN/TA voice STT & TTS with review-before-save), PWA (`manifest.webmanifest` + `sw.js`).
- **Central Backend Infrastructure (`supabase/`)**:
  - `migrations/001_initial_schema.sql`: Complete normalized PostgreSQL schema (UUID PKs, FKs, indexes, timestamps).
  - `migrations/002_rls_and_storage.sql`: Strict Row Level Security (RLS), maternal-permission-scoped partner helper function, private `medical-documents` Storage bucket policies, and Realtime publications.
  - `functions/ai-chat/` & `functions/notification-action/`: Secure Supabase Edge Functions.
- **Python FastAPI Service Layer (`backend/`)**:
  - Deterministic, clinician-reviewable medical warning rule engine (`app/rules/warning_engine.py`).
  - Smart Indian regional & seasonal nutrition engine with **Intelligent 3-Choice Food Replacement** (`app/nutrition/`).
  - Central stage-aware **Gemini AI Orchestrator** with typed user-scoped tools & audit logs (`app/agents/orchestrator.py`).
  - Private medical document upload, PyMuPDF/Pillow extraction, and **ReportLab Doctor-Ready PDF export** (`app/document_processing/processor.py`).
  - Interactive notification engine with FCM push integration and idempotent duplicate-action prevention (`app/notifications/fcm.py`).
  - Unified Central Health Timeline (`app/services/timeline_service.py`).
- **Deployment**: `docker-compose.yml`, `backend/Dockerfile`, `frontend/Dockerfile`, `.env.example`.

---

## Quick Start (Local Development)

### 1. Start the Python FastAPI Backend
```bash
cd backend
python -m uvicorn app.main:app --reload --port 8000
```
Health check: `http://localhost:8000/health`  
Interactive API docs: `http://localhost:8000/docs`

> Local dev automatically initializes `momnme_dev.db` (SQLite) and seeds the Indian food catalog. Set `DATABASE_URL` in `.env` to your Supabase PostgreSQL connection string for production.

### 2. Start the React 19 Frontend
```bash
cd frontend
npm install
npm run dev
```
Open: `http://localhost:5173`

---

## External Integrations & Clinical Review Status

The app runs end-to-end locally out of the box. Configure the following `.env` keys to enable external cloud providers:

| Integration | Env Variable(s) | Behavior When Unset |
|---|---|---|
| **Supabase Auth & DB** | `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_JWT_SECRET` | Uses local SQLite + bcrypt/JWT auth |
| **Supabase Private Storage** | `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_STORAGE_BUCKET` | Stores files privately under `backend/private_storage/` |
| **Google Gemini AI** | `GEMINI_API_KEY`, `GEMINI_MODEL` | Uses deterministic grounded responses from real DB records + rule engine |
| **Firebase Cloud Messaging** | `FIREBASE_CREDENTIALS_PATH`, `FIREBASE_PROJECT_ID` | Interactive notifications work in-app with idempotent backend actions |
| **Clinical Rules & Nutrition** | Configured in `app/rules/warning_engine.py` & `app/nutrition/food_data.py` | **Review required** by qualified clinicians prior to production medical release |

> **Safety Disclaimer:** MomNMe! provides tracking, educational guidance, and rule-based alerts only. It is **not** a diagnostic tool or substitute for professional medical advice. In India, call **108** for medical emergencies or **14416** (Tele-MANAS) for urgent mental health support.
