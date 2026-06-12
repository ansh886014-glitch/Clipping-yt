from __future__ import annotations

import asyncio
import inspect
import subprocess
from functools import lru_cache
from typing import Any, Callable

from .config import settings


ProgressCallback = Callable[[int, str], Any]


def _notify(progress_cb: ProgressCallback | None, pct: int, message: str) -> None:
    if not progress_cb:
        return
    result = progress_cb(max(0, min(100, int(pct))), message)
    if inspect.isawaitable(result):
        asyncio.get_event_loop().create_task(result)


@lru_cache(maxsize=1)
def _model():
    from faster_whisper import WhisperModel

    compute_type = "int8" if settings.whisper_device == "cpu" else "float16"
    return WhisperModel(settings.whisper_model, device=settings.whisper_device, compute_type=compute_type)


def _audio_duration(path: str) -> float:
    try:
        result = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                path,
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        return max(1.0, float(result.stdout.strip()))
    except Exception as exc:
        raise RuntimeError(f"ffprobe could not inspect audio file '{path}': {exc}") from exc


async def transcribe(audio_path: str, progress_cb: ProgressCallback | None = None) -> list[dict[str, Any]]:
    loop = asyncio.get_running_loop()

    def run_transcribe() -> list[dict[str, Any]]:
        duration = _audio_duration(audio_path)
        model = _model()
        segments_iter, _ = model.transcribe(audio_path, vad_filter=True)
        segments: list[dict[str, Any]] = []
        for segment in segments_iter:
            text = segment.text.strip()
            if not text:
                continue
            segments.append({"start": round(segment.start, 2), "end": round(segment.end, 2), "text": text})
            pct = int((min(segment.end, duration) / duration) * 100)
            loop.call_soon_threadsafe(_notify, progress_cb, pct, "Transcribing audio")
        return segments

    result = await loop.run_in_executor(None, run_transcribe)
    _notify(progress_cb, 100, "Transcription complete")
    return result
