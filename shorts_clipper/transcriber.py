from __future__ import annotations

import asyncio
import inspect
import logging
import subprocess
from functools import lru_cache
from typing import Any, Callable

from .config import settings

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[int, str], Any]

# Major languages supported by Whisper for auto-caption
SUPPORTED_LANGUAGES = {
    "": "Auto-detect",
    "en": "English", "hi": "Hindi", "es": "Spanish", "fr": "French",
    "de": "German", "ja": "Japanese", "ko": "Korean", "zh": "Chinese",
    "ar": "Arabic", "pt": "Portuguese", "ru": "Russian", "it": "Italian",
    "tr": "Turkish", "nl": "Dutch", "pl": "Polish", "sv": "Swedish",
    "id": "Indonesian", "th": "Thai", "vi": "Vietnamese", "uk": "Ukrainian",
    "ta": "Tamil", "te": "Telugu", "bn": "Bengali", "mr": "Marathi",
    "gu": "Gujarati", "ur": "Urdu",
}


def _notify(progress_cb: ProgressCallback | None, pct: int, message: str) -> None:
    if not progress_cb:
        return
    result = progress_cb(max(0, min(100, int(pct))), message)
    if inspect.isawaitable(result):
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(result)
        except RuntimeError:
            pass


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


async def transcribe(
    audio_path: str,
    progress_cb: ProgressCallback | None = None,
    language: str = "",
) -> dict[str, Any]:
    """Transcribe audio and return segments with detected language.

    Args:
        audio_path: Path to audio file.
        progress_cb: Optional progress callback (pct, message).
        language: ISO 639-1 language code. Empty string = auto-detect.

    Returns:
        Dict with 'segments' (list of {start, end, text}) and 'language' (detected ISO code).
    """
    loop = asyncio.get_running_loop()

    def run_transcribe() -> dict[str, Any]:
        duration = _audio_duration(audio_path)
        model = _model()

        # Prepare transcribe kwargs
        transcribe_kwargs: dict[str, Any] = {"vad_filter": True}
        if language and language in SUPPORTED_LANGUAGES:
            transcribe_kwargs["language"] = language
            logger.info(f"Transcribing in specified language: {SUPPORTED_LANGUAGES.get(language, language)}")
        else:
            logger.info("Transcribing with auto-detect language.")

        segments_iter, info = model.transcribe(audio_path, **transcribe_kwargs)

        detected_lang = getattr(info, "language", language or "en")
        logger.info(f"Detected language: {detected_lang} (probability: {getattr(info, 'language_probability', 'N/A')})")

        segments: list[dict[str, Any]] = []
        last_pct = -1
        safe_duration = max(duration, 1.0)
        
        for segment in segments_iter:
            text = segment.text.strip()
            if not text:
                continue
            segments.append({"start": round(segment.start, 2), "end": round(segment.end, 2), "text": text})
            pct = int((min(segment.end, safe_duration) / safe_duration) * 100)
            
            # Throttle progress callbacks to when percentage actually changes
            if pct > last_pct:
                loop.call_soon_threadsafe(_notify, progress_cb, pct, "Transcribing audio")
                last_pct = pct

        return {"segments": segments, "language": detected_lang}

    result = await loop.run_in_executor(None, run_transcribe)
    _notify(progress_cb, 100, "Transcription complete")
    return result
