from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any


class JobStore:
    def __init__(self, database_path: str = "data/clipper.sqlite3") -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self):
        return sqlite3.connect(self.database_path)

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url TEXT NOT NULL,
                    status TEXT NOT NULL,
                    progress INTEGER NOT NULL DEFAULT 0,
                    message TEXT,
                    result_json TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

            columns = {
                row[1] for row in conn.execute("PRAGMA table_info(jobs)").fetchall()
            }
            if "progress" not in columns:
                conn.execute("ALTER TABLE jobs ADD COLUMN progress INTEGER NOT NULL DEFAULT 0")

    def create_job(self, url: str) -> int:
        now = datetime.utcnow().isoformat()
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO jobs (url, status, progress, message, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                (url, "queued", 0, "Waiting to start", now, now),
            )
            return int(cursor.lastrowid)

    def update_job(
        self,
        job_id: int,
        status: str,
        message: str = "",
        progress: int | None = None,
        result: dict[str, Any] | None = None,
    ) -> None:
        now = datetime.utcnow().isoformat()
        result_json = json.dumps(result, indent=2) if result is not None else None
        normalized_progress = None if progress is None else max(0, min(100, int(progress)))
        with self._connect() as conn:
            if result is None and normalized_progress is None:
                conn.execute(
                    "UPDATE jobs SET status = ?, message = ?, updated_at = ? WHERE id = ?",
                    (status, message, now, job_id),
                )
            elif result is None:
                conn.execute(
                    "UPDATE jobs SET status = ?, progress = ?, message = ?, updated_at = ? WHERE id = ?",
                    (status, normalized_progress, message, now, job_id),
                )
            elif normalized_progress is None:
                conn.execute(
                    "UPDATE jobs SET status = ?, message = ?, result_json = ?, updated_at = ? WHERE id = ?",
                    (status, message, result_json, now, job_id),
                )
            else:
                conn.execute(
                    "UPDATE jobs SET status = ?, progress = ?, message = ?, result_json = ?, updated_at = ? WHERE id = ?",
                    (status, normalized_progress, message, result_json, now, job_id),
                )

    def get_job(self, job_id: int) -> dict[str, Any] | None:
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return self._row_to_dict(row) if row else None

    def list_jobs(self, limit: int = 20) -> list[dict[str, Any]]:
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT * FROM jobs ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [self._row_to_dict(row) for row in rows]

    def _row_to_dict(self, row) -> dict[str, Any]:
        result = dict(row)
        result["progress"] = int(result.get("progress") or 0)
        if result.get("result_json"):
            result["result"] = json.loads(result["result_json"])
        result.pop("result_json", None)
        return result
