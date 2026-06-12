# AI Shorts Clipper

AI Shorts Clipper is evolving into a premium creator operating system for turning long-form videos into viral Shorts. The existing Python pipeline remains the processing core, now wrapped by a FastAPI realtime API and a cinematic Next.js studio interface.

## What Is Included

- YouTube download and metadata extraction with `yt-dlp`
- Whisper transcription with timestamps
- Claude-powered viral moment detection, with mock fallback for local testing
- Optional visual motion analysis with OpenCV
- Vertical 9:16 clip rendering with captions and color boost
- YouTube Data API upload module, disabled by default
- Flask dashboard for submitting URLs and reviewing job status
- SQLite job/result tracking
- FastAPI API with WebSocket job updates
- Next.js 15 creator dashboard with animated viral timelines, AI terminal, Shorts preview cards, and agent status panels
- Agent orchestration layer for Viral, Editing, Publishing, Analytics, and Growth agents
- Timeline planning services for future multi-track editing features

## Legal Use

Use this for your own videos, licensed content, or creator partnerships. Automatic clipping and uploading of other creators' videos can violate copyright, platform policy, and monetization rules.

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy config.example.json config.json
cd frontend
npm install
copy .env.example .env.local
```

Install FFmpeg separately and make sure `ffmpeg` is on your `PATH`.

## Run The Premium App

Terminal 1:

```bash
python run_api.py
```

Terminal 2:

```bash
cd frontend
npm run dev
```

Open `http://127.0.0.1:3000`.

## Run The Legacy Flask Web App

```bash
python run.py
```

Open `http://127.0.0.1:5000`.

## Run From CLI

```bash
python main.py --url "https://www.youtube.com/watch?v=VIDEO_ID"
```

## API Keys

The app now supports NVIDIA NIM/OpenAI-compatible models as the default AI provider.

Use environment variables for secrets. Do not paste keys into source files.

```bash
AI_PROVIDER=nvidia
NVIDIA_API_KEY=your_rotated_nvidia_key
NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1
NVIDIA_LLM_MODEL=deepseek-ai/deepseek-v4-pro
NVIDIA_VISION_MODEL=google/gemma-4-31b-it
```

Set `anthropic_api_key` only if you switch `ai_provider` back to `anthropic`. Without a remote model key, `mock_ai_when_unconfigured` creates deterministic sample moments from the transcript so you can test the rest of the pipeline.

For YouTube upload:

1. Create a Google Cloud project.
2. Enable YouTube Data API v3.
3. Create OAuth client credentials for a desktop app.
4. Save the downloaded file as `client_secret.json`.
5. Set `auto_upload` to `true` only after you are ready to publish.

Uploads default to `private` via `privacy_status`.

## Supabase Auth

The Next.js app includes Supabase SSR/browser clients and a starter RLS migration in `supabase/migrations/0001_creator_os.sql`.

Set these in `frontend/.env.local`:

```bash
NEXT_PUBLIC_SUPABASE_URL=your_supabase_project_url
NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY=your_publishable_key
```

Only use publishable keys in the frontend. Never expose a Supabase service role key to the browser.

## Puter.js Generation Hooks

The studio includes browser-side hooks for Puter-powered image and video generation. If Puter.js is available in the browser session, the Open Model Generator panel can call:

- `puter.ai.txt2img`
- `puter.ai.txt2vid`

## Project Layout

```text
shorts_clipper/       Core pipeline modules
api_app.py            FastAPI + WebSocket backend
frontend/             Next.js 15 premium creator OS
templates/            Flask HTML
static/               Dashboard CSS and JS
downloads/            Source videos, created at runtime
clips/                Rendered Shorts, created at runtime
data/                 SQLite database and results, created at runtime
```

## New Architecture

```text
Next.js Studio
  -> FastAPI REST/WebSocket API
    -> existing ShortsClipperPipeline
      -> downloader/transcriber/detector/editor/uploader
    -> CreatorAgentOrchestrator
    -> JobStore
```

The Flask app is still available for compatibility, but the new product direction is `frontend/` + `api_app.py`.
