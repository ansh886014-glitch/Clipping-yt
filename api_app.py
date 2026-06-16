from __future__ import annotations

import asyncio
import logging
import os
import threading
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Depends, Header, Request, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from shorts_clipper.agents import CreatorAgentOrchestrator
from shorts_clipper.config import load_config
from shorts_clipper.downloader import validate_youtube_url
from shorts_clipper.pipeline import ShortsClipperPipeline
from shorts_clipper.storage import JobStore


logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

config = load_config()
store = JobStore(config.database_path)
app = FastAPI(title="AI Shorts Clipper API", version="0.2.0")

clips_dir = Path(config.output_dir)
clips_dir.mkdir(parents=True, exist_ok=True)
downloads_dir = Path(config.download_dir)
downloads_dir.mkdir(parents=True, exist_ok=True)

import shutil
if not shutil.which("ffmpeg"):
    logging.warning("⚠️  ffmpeg not found on PATH. Video rendering will be skipped. Install ffmpeg: https://ffmpeg.org/download.html")
if not shutil.which("ffprobe"):
    logging.warning("⚠️  ffprobe not found on PATH. Transcription duration detection may fail.")

ALLOWED_ORIGINS = [
    "https://frontend-jade-one-10.vercel.app",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    *[o.strip() for o in (os.getenv("CORS_ORIGINS", "")).split(",") if o.strip()],
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/clips", StaticFiles(directory=str(clips_dir)), name="clips")
app.mount("/downloads", StaticFiles(directory=str(downloads_dir)), name="downloads")


class ProcessRequest(BaseModel):
    url: str
    hasRights: bool = False
    language: str = ""

def verify_api_key(x_api_key: str = Header(default="")):
    if config.api_key:
        if not x_api_key or x_api_key != config.api_key:
            raise HTTPException(status_code=401, detail="Invalid API Key")
    return x_api_key

active_jobs_per_ip: dict[str, int] = {}
MAX_ACTIVE_JOBS = 5


@app.get("/")
def read_root() -> dict[str, str]:
    return {"status": "AI Shorts Clipper API is running. Point your frontend here!"}

@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "ai-shorts-clipper"}


@app.get("/api/languages", dependencies=[Depends(verify_api_key)])
def list_languages() -> dict[str, Any]:
    from shorts_clipper.transcriber import SUPPORTED_LANGUAGES
    return {"languages": SUPPORTED_LANGUAGES}


@app.get("/api/jobs", dependencies=[Depends(verify_api_key)])
def list_jobs() -> dict[str, Any]:
    return {"jobs": store.list_jobs()}


@app.get("/api/jobs/{job_id}", dependencies=[Depends(verify_api_key)])
def get_job(job_id: int) -> dict[str, Any]:
    job = store.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@app.post("/api/process", dependencies=[Depends(verify_api_key)])
def process_video(payload: ProcessRequest, request: Request, background_tasks: BackgroundTasks) -> dict[str, Any]:
    youtube_url = payload.url.strip()
    if not youtube_url:
        raise HTTPException(status_code=400, detail="No URL provided")

    if not validate_youtube_url(youtube_url):
        raise HTTPException(status_code=400, detail="Enter a valid YouTube video or Shorts URL")

    if not payload.hasRights:
        raise HTTPException(
            status_code=400,
            detail="Confirm that you own, license, or have permission to clip this video",
        )

    client_ip = request.client.host if request.client else "unknown"
    if active_jobs_per_ip.get(client_ip, 0) >= MAX_ACTIVE_JOBS:
        raise HTTPException(status_code=429, detail="Too many active jobs. Please wait for current jobs to finish.")

    job_id = store.create_job(youtube_url)
    store.update_job(job_id, "queued", "Queued inside the creator operating system", progress=0)
    
    active_jobs_per_ip[client_ip] = active_jobs_per_ip.get(client_ip, 0) + 1

    requested_language = payload.language

    def run_pipeline() -> None:
        try:
            pipeline = ShortsClipperPipeline(config, store)
            result = pipeline.process_video(youtube_url, job_id=job_id, language=requested_language)
            moments = [clip.get("moment_data", {}) for clip in result.get("clips", [])]
            result["agents"] = CreatorAgentOrchestrator(config.auto_upload).run_briefing(moments, result.get("clips", []))
            store.update_job(job_id, "done", "Creator agents finished the run", progress=100, result=result)

        except Exception as exc:
            logging.exception("Pipeline failed")
            store.update_job(job_id, "failed", str(exc))
        finally:
            if client_ip in active_jobs_per_ip:
                active_jobs_per_ip[client_ip] = max(0, active_jobs_per_ip[client_ip] - 1)

    background_tasks.add_task(run_pipeline)
    return {"job_id": job_id, "status": "queued"}


@app.websocket("/ws/jobs/{job_id}")
async def job_socket(websocket: WebSocket, job_id: int):
    await websocket.accept()
    previous_signature = None
    try:
        while True:
            job = store.get_job(job_id)
            if job:
                signature = (job.get("status"), job.get("message"), job.get("updated_at"))
                if signature != previous_signature:
                    previous_signature = signature
                    await websocket.send_json({"type": "job_update", "job": job})
                if job.get("status") in {"done", "failed"}:

                    await websocket.send_json({"type": "job_final", "job": job})
                    return
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        return
