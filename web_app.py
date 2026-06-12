from __future__ import annotations

import logging
import threading
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_from_directory

from shorts_clipper.config import load_config
from shorts_clipper.downloader import validate_youtube_url
from shorts_clipper.pipeline import ShortsClipperPipeline
from shorts_clipper.storage import JobStore


logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

config = load_config()
store = JobStore(config.database_path)
app = Flask(__name__)


@app.get("/")
def index():
    return render_template("index.html", auto_upload=config.auto_upload, privacy_status=config.privacy_status)


@app.get("/api/jobs")
def list_jobs():
    return jsonify({"jobs": store.list_jobs()})


@app.get("/api/jobs/<int:job_id>")
def get_job(job_id: int):
    job = store.get_job(job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404
    return jsonify(job)


@app.get("/clips/<path:filename>")
def clip_file(filename: str):
    clips_dir = Path(config.output_dir)
    clips_dir.mkdir(parents=True, exist_ok=True)
    return send_from_directory(clips_dir, filename)


@app.post("/api/process")
def process_video():
    data = request.get_json(silent=True) or {}
    youtube_url = str(data.get("url", "")).strip()
    has_rights = bool(data.get("hasRights", False))

    if not youtube_url:
        return jsonify({"error": "No URL provided"}), 400

    if not validate_youtube_url(youtube_url):
        return jsonify({"error": "Enter a valid YouTube video or Shorts URL"}), 400

    if not has_rights:
        return jsonify({"error": "Confirm that you own, license, or have permission to clip this video"}), 400

    job_id = store.create_job(youtube_url)

    def run_pipeline() -> None:
        try:
            pipeline = ShortsClipperPipeline(config, store)
            pipeline.process_video(youtube_url, job_id=job_id)
        except Exception as exc:
            logging.exception("Pipeline failed")
            store.update_job(job_id, "failed", str(exc))

    thread = threading.Thread(target=run_pipeline, daemon=True)
    thread.start()

    return jsonify({"job_id": job_id, "status": "queued"})
