# TODO - Production readiness + npm run dev working

## What I found
- Frontend is Next.js (frontend/package.json uses `next dev --turbopack`).
- Frontend calls backend via:
  - REST: `${NEXT_PUBLIC_API_URL}/api/...` (default `http://127.0.0.1:8000`)
  - WebSocket: derived from API URL (wss/ws).
- Next API route `/api/ai/task` requires `process.env.NVIDIA_API_KEY` only when the user triggers “Run Agent”.
- Backend FastAPI (`api_app.py`) loads `config = load_config()` on import; `load_config()` supports missing `config.json` by falling back to env.
- ShortsClipperPipeline currently uses `asyncio.run()` inside `process_video()` (threaded runner calls sync method).

## Plan

### Step 1 — Make `npm run dev` robust out-of-box
- Ensure `frontend/.env.local` is created from `.env.example` automatically.
- Update `frontend/package.json` dev script to copy `.env.example` → `.env.local` if `.env.local` doesn’t exist.
- (Optional) Add a lightweight console warning in the UI if backend is unreachable (already largely done).

### Step 2 — Add backend startup hardening
- Add startup dependency checks on FastAPI import/start:
  - Validate `ffmpeg` and `ffprobe` existence (since rendering/transcribe require them).
  - If missing, keep server running but mark jobs as `failed` with a clear message on first run.

### Step 3 — Fix asyncio.run risk
- Refactor `ShortsClipperPipeline` so it doesn’t use `asyncio.run()` inside arbitrary execution contexts.
- Provide a safe sync wrapper for thread execution.

### Step 4 — Align status values consistently
- Ensure `api_app.py` WebSocket final statuses match pipeline/store transitions.
- Standardize status/message fields written to sqlite.

### Step 5 — Add small quality gates
- Add minimal lint/typecheck scripts to run locally:
  - `cd frontend && npm run lint` and `npm run typecheck`
  - Python: add `python -m compileall` or ruff/black later (optional).

## Expected results
- `cd frontend && npm run dev` works without manual env creation.
- Backend can start even without FFmpeg (and reports clean errors when pipeline is invoked).
- Pipeline execution won’t crash due to event-loop misuse.

