from __future__ import annotations

import asyncio
import inspect
from urllib.parse import urlparse
from pathlib import Path
from typing import Any, Callable

from .config import settings


ProgressCallback = Callable[[int, str], Any]

VALID_YOUTUBE_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "youtu.be",
}


def _notify(progress_cb: ProgressCallback | None, pct: int, message: str) -> None:
    if not progress_cb:
        return
    result = progress_cb(max(0, min(100, int(pct))), message)
    if inspect.isawaitable(result):
        loop = asyncio.get_event_loop()
        loop.create_task(result)


def validate_youtube_url(url: str) -> bool:
    try:
        parsed = urlparse(url.strip())
    except Exception:
        return False

    if parsed.scheme not in {"http", "https"}:
        return False

    host = parsed.hostname.lower() if parsed.hostname else ""
    if host in {"localhost", "127.0.0.1", "0.0.0.0", "::1"} or host.startswith("192.168.") or host.startswith("10."):
        return False
        
    if host not in VALID_YOUTUBE_HOSTS:
        return False

    if host == "youtu.be":
        return bool(parsed.path.strip("/"))

    path = parsed.path.rstrip("/")
    if path in {"", "/"}:
        return False

    return path.startswith("/watch") or path.startswith("/shorts/") or path.startswith("/live/")


async def download_video(url: str, output_dir: str, progress_cb: ProgressCallback | None = None) -> dict[str, Any]:
    try:
        import yt_dlp
    except ImportError as exc:
        raise RuntimeError("yt-dlp is not installed.") from exc

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    loop = asyncio.get_running_loop()

    def run_download() -> dict[str, Any]:
        def hook(data: dict[str, Any]) -> None:
            if data.get("status") == "downloading":
                total = data.get("total_bytes") or data.get("total_bytes_estimate") or 0
                downloaded = data.get("downloaded_bytes") or 0
                pct = int((downloaded / total) * 100) if total else 0
                loop.call_soon_threadsafe(_notify, progress_cb, pct, "Downloading source video")
            elif data.get("status") == "finished":
                loop.call_soon_threadsafe(_notify, progress_cb, 95, "Finalizing media files")

        ydl_opts = {
            "format": "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]/best[height<=720]/best",
            "outtmpl": str(output_path / "%(id)s.%(ext)s"),
            "merge_output_format": "mp4",
            "noplaylist": True,
            "ffmpeg_location": ".",
            "quiet": True,
            "no_warnings": True,
            "writeautomaticsub": False,
            "writesubtitles": False,
            "keepvideo": True,
            "progress_hooks": [hook],
            "http_headers": {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            },
            "socket_timeout": 30,
            "retries": 3,
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "m4a",
                    "preferredquality": "128",
                }
            ],
        }

        # Check for cookies from environment or file
        import os
        cookies_env = os.environ.get("YOUTUBE_COOKIES")
        cookies_path = Path("cookies.txt")
        
        if cookies_env:
            # Write env var to a temporary file for yt-dlp to use
            import tempfile
            temp_cookie_path = Path(tempfile.gettempdir()) / "youtube_cookies.txt"
            temp_cookie_path.write_text(cookies_env)
            ydl_opts["cookiefile"] = str(temp_cookie_path.absolute())
        elif cookies_path.exists():
            ydl_opts["cookiefile"] = str(cookies_path.absolute())
        else:
            # Fallback player bypasses
            ydl_opts["extractor_args"] = {
                "youtube": {
                    "player_client": ["web", "ios", "mweb"],
                    "player_skip": ["webpage", "config"],
                }
            }


        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            duration = int(info.get("duration") or 0)
            if duration > settings.max_video_duration_secs:
                raise ValueError(
                    f"Video is {duration} seconds long; maximum allowed is {settings.max_video_duration_secs} seconds."
                )
            info = ydl.extract_info(url, download=True)

        video_id = str(info["id"])
        video_path = output_path / f"{video_id}.mp4"
        audio_path = output_path / f"{video_id}.m4a"
        if not video_path.exists():
            matches = list(output_path.glob(f"{video_id}.*"))
            video_matches = [path for path in matches if path.suffix.lower() in {".mp4", ".mkv", ".webm"}]
            if video_matches:
                video_path = video_matches[0]

        return {
            "video_path": str(video_path),
            "audio_path": str(audio_path if audio_path.exists() else video_path),
            "title": info.get("title", "Untitled video"),
            "duration": int(info.get("duration") or 0),
            "video_id": video_id,
            "channel": info.get("channel") or info.get("uploader") or "",
            "thumbnail_url": info.get("thumbnail", ""),
            "description": info.get("description", ""),
            "chapters": info.get("chapters") or [],
            "webpage_url": info.get("webpage_url", url),
        }

    result = await loop.run_in_executor(None, run_download)
    _notify(progress_cb, 100, "Download complete")
    return result
