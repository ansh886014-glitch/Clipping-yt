from __future__ import annotations

import asyncio
import inspect
import re
from pathlib import Path
from typing import Any, Callable


ProgressCallback = Callable[[int, str], Any]


def _slug(value: str, fallback: str = "clip") -> str:
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", value.strip()).strip("-")
    return slug[:80] or fallback


def _notify(progress_cb: ProgressCallback | None, pct: int, message: str) -> None:
    if not progress_cb:
        return
    result = progress_cb(max(0, min(100, int(pct))), message)
    if inspect.isawaitable(result):
        asyncio.create_task(result)


def _wrap_words(text: str, words_per_line: int = 6) -> str:
    words = text.strip().split()
    lines = [" ".join(words[index : index + words_per_line]) for index in range(0, len(words), words_per_line)]
    return "\n".join(lines[:2])


def _escape_drawtext(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "\\'")
        .replace(",", "\\,")
        .replace("[", "\\[")
        .replace("]", "\\]")
        .replace("\n", "\\n")
    )


def _caption_filters(clip_meta: dict[str, Any], transcript_segments: list[dict[str, Any]]) -> list[str]:
    start = float(clip_meta["start_seconds"])
    end = float(clip_meta["end_seconds"])
    filters: list[str] = []
    for segment in transcript_segments:
        seg_start = float(segment.get("start", 0))
        seg_end = float(segment.get("end", seg_start))
        if seg_start >= end or seg_end <= start:
            continue
        text = _wrap_words(str(segment.get("text", "")))
        if not text:
            continue
        rel_start = max(0.0, seg_start - start)
        rel_end = max(rel_start + 0.1, min(end - start, seg_end - start))
        filters.append(
            "drawtext="
            f"text='{_escape_drawtext(text)}':"
            "fontcolor=white:fontsize=52:"
            "borderw=4:bordercolor=black:"
            "line_spacing=10:"
            "x=(w-text_w)/2:y=h-(text_h*2)-180:"
            f"enable='between(t,{rel_start:.2f},{rel_end:.2f})'"
        )
    return filters


def _parse_progress(line: str, duration: float) -> int | None:
    match = re.search(r"time=(\d+):(\d+):(\d+(?:\.\d+)?)", line)
    if not match:
        return None
    hours, minutes, seconds = match.groups()
    current = int(hours) * 3600 + int(minutes) * 60 + float(seconds)
    return int((current / max(duration, 0.1)) * 100)


async def _run_ffmpeg(command: list[str], duration: float, progress_cb: ProgressCallback | None) -> str:
    process = await asyncio.create_subprocess_exec(
        *command,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stderr_parts: list[str] = []
    assert process.stderr is not None
    while True:
        line_bytes = await process.stderr.readline()
        if not line_bytes:
            break
        line = line_bytes.decode("utf-8", errors="replace").strip()
        stderr_parts.append(line)
        pct = _parse_progress(line, duration)
        if pct is not None:
            _notify(progress_cb, pct, "Rendering clip")
    return_code = await process.wait()
    stderr = "\n".join(stderr_parts)
    if return_code != 0:
        raise RuntimeError(f"ffmpeg failed with exit code {return_code}: {stderr}")
    return stderr


async def render_clip(
    video_path: str,
    clip_meta: dict[str, Any],
    transcript_segments: list[dict[str, Any]],
    output_dir: str,
    progress_cb: ProgressCallback | None = None,
) -> dict[str, Any]:
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    start = float(clip_meta["start_seconds"])
    end = float(clip_meta["end_seconds"])
    duration = max(0.1, end - start)
    stem = _slug(f"{clip_meta.get('title', 'clip')}-{int(start)}-{int(end)}")
    clip_path = output_path / f"{stem}.mp4"
    thumbnail_path = output_path / f"{stem}_thumb.jpg"

    filters = [
        "scale=1080:1920:force_original_aspect_ratio=increase",
        "crop=1080:1920",
        "fps=fps=min(60\\,source_fps)",
    ]
    filters.extend(_caption_filters(clip_meta, transcript_segments))

    render_command = [
        "ffmpeg",
        "-y",
        "-ss",
        str(start),
        "-i",
        video_path,
        "-t",
        str(duration),
        "-vf",
        ",".join(filters),
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-movflags",
        "+faststart",
        str(clip_path),
    ]
    await _run_ffmpeg(render_command, duration, progress_cb)

    thumb_at = start + (duration * 0.2)
    thumb_command = [
        "ffmpeg",
        "-y",
        "-ss",
        f"{thumb_at:.2f}",
        "-i",
        video_path,
        "-vframes",
        "1",
        "-vf",
        "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920",
        str(thumbnail_path),
    ]
    await _run_ffmpeg(thumb_command, 1, None)

    file_size_mb = round(clip_path.stat().st_size / (1024 * 1024), 2)
    return {
        "clip_path": str(clip_path),
        "clip_url": f"/clips/{clip_path.name}",
        "thumbnail_path": str(thumbnail_path),
        "thumbnail_url": f"/clips/{thumbnail_path.name}",
        "duration": round(duration, 2),
        "file_size_mb": file_size_mb,
        "title": clip_meta.get("title", "Viral Moment"),
    }
