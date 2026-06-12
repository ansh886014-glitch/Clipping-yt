from __future__ import annotations

import asyncio
import logging
import threading
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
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

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(dict.fromkeys([config.frontend_origin, "http://localhost:3000", "http://127.0.0.1:3000"])),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/clips", StaticFiles(directory=str(clips_dir)), name="clips")
app.mount("/downloads", StaticFiles(directory=str(downloads_dir)), name="downloads")


class ProcessRequest(BaseModel):
    url: str
    hasRights: bool = False


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "ai-shorts-clipper"}


@app.get("/api/jobs")
def list_jobs() -> dict[str, Any]:
    return {"jobs": store.list_jobs()}


@app.get("/api/jobs/{job_id}")
def get_job(job_id: int) -> dict[str, Any]:
    job = store.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@app.post("/api/process")
def process_video(payload: ProcessRequest) -> dict[str, Any]:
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

    job_id = store.create_job(youtube_url)
    store.update_job(job_id, "queued", "Queued inside the creator operating system", progress=0)

    def run_pipeline() -> None:
        try:
            pipeline = ShortsClipperPipeline(config, store)
            result = pipeline.process_video(youtube_url, job_id=job_id)
            moments = [clip.get("moment_data", {}) for clip in result.get("clips", [])]
            result["agents"] = CreatorAgentOrchestrator(config.auto_upload).run_briefing(moments, result.get("clips", []))
            store.update_job(job_id, "completed", "Creator agents finished the run", progress=100, result=result)
        except Exception as exc:
            logging.exception("Pipeline failed")
            store.update_job(job_id, "failed", str(exc))

    thread = threading.Thread(target=run_pipeline, daemon=True)
    thread.start()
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
                if job.get("status") in {"completed", "failed"}:
                    await websocket.send_json({"type": "job_final", "job": job})
                    return
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        return
