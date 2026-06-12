from __future__ import annotations

import asyncio
import threading
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from fastapi import WebSocket


class JobStatus(str, Enum):
    QUEUED = "queued"
    DOWNLOADING = "downloading"
    TRANSCRIBING = "transcribing"
    DETECTING = "detecting"
    RENDERING = "rendering"
    UPLOADING = "uploading"
    DONE = "done"
    FAILED = "failed"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class Job:
    job_id: str
    url: str
    status: JobStatus = JobStatus.QUEUED
    progress: int = 0
    message: str = "Queued"
    clips: list[dict[str, Any]] = field(default_factory=list)
    error: str | None = None
    created_at: str = field(default_factory=utc_now)
    updated_at: str = field(default_factory=utc_now)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["status"] = self.status.value
        return data


class JobStore:
    def __init__(self, database_path: str = "data/clipper.sqlite3") -> None:
        self._jobs: dict[str, Job] = {}
        self._websockets: dict[str, set[WebSocket]] = {}
        self._lock = threading.RLock()
        self._database_path = database_path

    def create_job(self, url: str) -> Job:
        job = Job(job_id=uuid4().hex, url=url)
        with self._lock:
            self._jobs[job.job_id] = job
        return job

    def get_job(self, job_id: str) -> Job | None:
        with self._lock:
            return self._jobs.get(job_id)

    def update_job(
        self,
        job_id: str,
        status: JobStatus,
        message: str,
        progress: int,
        *,
        clips: list[dict[str, Any]] | None = None,
        error: str | None = None,
    ) -> Job:
        with self._lock:
            job = self._jobs[job_id]
            job.status = status
            job.message = message
            job.progress = max(0, min(100, int(progress)))
            job.updated_at = utc_now()
            if clips is not None:
                job.clips = clips
            if error is not None:
                job.error = error
            return job

    def list_jobs(self) -> list[Job]:
        with self._lock:
            return sorted(self._jobs.values(), key=lambda job: job.created_at, reverse=True)

    def delete_job(self, job_id: str) -> bool:
        with self._lock:
            existed = self._jobs.pop(job_id, None) is not None
            self._websockets.pop(job_id, None)
            return existed

    def register_ws(self, job_id: str, websocket: WebSocket) -> None:
        with self._lock:
            self._websockets.setdefault(job_id, set()).add(websocket)

    def unregister_ws(self, job_id: str, websocket: WebSocket) -> None:
        with self._lock:
            sockets = self._websockets.get(job_id)
            if not sockets:
                return
            sockets.discard(websocket)
            if not sockets:
                self._websockets.pop(job_id, None)

    async def broadcast(self, job_id: str) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            sockets = list(self._websockets.get(job_id, set()))
        if not job or not sockets:
            return

        stale: list[WebSocket] = []
        payload = job.to_dict()
        for websocket in sockets:
            try:
                await websocket.send_json(payload)
            except Exception:
                stale.append(websocket)

        if stale:
            with self._lock:
                sockets_set = self._websockets.get(job_id)
                if sockets_set:
                    for websocket in stale:
                        sockets_set.discard(websocket)


job_store = JobStore()
