# Audiobook Reels Studio

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Async%20Backend-009688?style=flat-square&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?style=flat-square&logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-5.x-3178C6?style=flat-square&logo=typescript&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-5.x-646CFF?style=flat-square&logo=vite&logoColor=white)
![Playwright](https://img.shields.io/badge/Playwright-Automation-2EAD33?style=flat-square)
![FFmpeg](https://img.shields.io/badge/FFmpeg-Media%20Pipeline-007808?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)

A full-stack AI short-video production studio built with **FastAPI**, **React + TypeScript**, **Google Gemini API**, **Playwright**, and **FFmpeg/FFprobe**. It orchestrates multi-stage script generation, automated rendering, media verification, human-in-the-loop (HITL) approval, and scheduled publishing through an explicit state machine.

![Audiobook Reels Studio Dashboard](stitch_audiobook_reels_studio/tong_quan/screen.png)

---

## Workflow Pipeline

```mermaid
flowchart LR
    A["Topic &amp; Prompt Builder"] --> B["Gemini API Two-Stage<br/>Script &amp; Schema Validation"]
    B --> C["Automated Video Render &amp;<br/>FFmpeg/FFprobe Verification"]
    C --> D["Human-in-the-Loop<br/>Review Workspace"]
    D --> E["Queue &amp; Scheduled<br/>Publishing"]
```

---

## Key Engineering Highlights

- **Asynchronous FastAPI Backend:** Built with `FastAPI`, `asyncio`, `Pydantic`, and `SQLite / aiosqlite` (`backend/app/`) with typed OpenAPI schema generation (`npm run gen:api`).
- **Explicit State-Machine Orchestration:** Manages idea generation, multi-scene script synthesis, render retries, and durable send/schedule guards (`backend/app/state_machine.py` & services) so partially failed jobs recover cleanly without duplicate side effects.
- **Two-Stage Gemini Generation & Validation:** Separates creative ideation from structured multi-scene prompt generation with schema checks and configurable retry policies.
- **Media Automation & Verification:** Coordinates Playwright browser workers alongside `FFmpeg`/`FFprobe` checks to validate audio/video output prior to review.
- **React + TypeScript Review Studio:** Responsive workspace built with React 18, TypeScript, Vite, Tailwind CSS, and TanStack React Query for reviewing ideas, previewing generated videos, managing channel profiles, and monitoring queue schedules.
- **Automated Test Suite & Credential Hygiene:** Backed by **23 automated `pytest` modules** covering state transitions, repositories, Gemini retry/review logic, batch scheduling, and publishing identity. Runtime cookies, API keys, queued artifacts, and local databases are strictly excluded from version control.

---

## Project Structure

```text
audiobook-reels-studio/
├── backend/
│   ├── app/
│   │   ├── api/            # FastAPI REST endpoints
│   │   ├── schemas/        # Pydantic request/response models
│   │   ├── services/       # Gemini orchestration, Playwright workers, scheduling
│   │   ├── state_machine.py
│   │   └── main_app.py     # FastAPI entry point
│   ├── scripts/            # Dev seed & cleanup helpers
│   └── requirements.txt
├── frontend/
│   ├── src/                # React + TypeScript + TanStack Query UI
│   └── package.json
├── stitch_audiobook_reels_studio/  # UI design specs & visual mockups
├── tests/                  # 23 pytest modules
├── config.yaml             # Non-secret automation tuning defaults
└── openapi.json
```

---

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- `FFmpeg` / `FFprobe` installed on `PATH` (or set `FFPROBE_PATH`)

### 1. Backend Setup
```bash
cp .env.example .env
# Fill in your Gemini API key and local paths in .env

pip install -r backend/requirements.txt
python -m playwright install chromium
python -m uvicorn backend.app.main_app:app --host 127.0.0.1 --port 8000
```

### 2. Frontend Setup
```bash
cd frontend
npm ci
npm run dev
```

Open `http://localhost:5173` in your browser to access the Review Studio.

---

## Testing

```bash
python -m pytest -q
```

---

## License

MIT — see [LICENSE](LICENSE).
