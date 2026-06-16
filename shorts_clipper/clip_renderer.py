from __future__ import annotations

import asyncio
import inspect
import logging
import re
import shutil
from pathlib import Path
from typing import Any, Callable

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[int, str], Any]

# Scripts that need specific font families
_CJK_LANGS = {"zh", "ja", "ko"}
_DEVANAGARI_LANGS = {"hi", "mr", "ne", "sa"}
_ARABIC_LANGS = {"ar", "ur", "fa"}
_BENGALI_LANGS = {"bn"}
_TAMIL_LANGS = {"ta"}
_TELUGU_LANGS = {"te"}
_GUJARATI_LANGS = {"gu"}
_CYRILLIC_LANGS = {"ru", "uk", "bg", "sr"}
_THAI_LANGS = {"th"}


def _slug(value: str, fallback: str = "clip") -> str:
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", (value or "").strip()).strip("-")
    return slug[:80] or fallback


def _discover_font(language: str = "en", user_font: str = "") -> str:
    """Find a system font that supports the given language's script."""
    if user_font:
        p = Path(user_font)
        if p.exists():
            return str(p).replace("\\", "/")

    import platform
    system = platform.system()

    # Linux font paths (Railway/Docker)
    linux_font_dirs = [
        Path("/usr/share/fonts"),
        Path("/usr/local/share/fonts"),
        Path("/app/fonts"),
    ]

    # Windows font directory
    win_fonts = Path("C:/Windows/Fonts")

    # Font candidates per script family
    if language in _CJK_LANGS:
        candidates = [
            "noto-cjk/NotoSansCJK-Regular.ttc",
            "noto/NotoSansCJK-Regular.ttc",
            "NotoSansCJK-Regular.ttc",
            "msyh.ttc",
        ]
        flat_candidates = ["NotoSansCJK-Regular.ttc", "NotoSansSC-Regular.ttf"]
    elif language in _DEVANAGARI_LANGS:
        candidates = ["truetype/noto/NotoSansDevanagari-Regular.ttf", "NotoSansDevanagari-Regular.ttf"]
        flat_candidates = ["NotoSansDevanagari-Regular.ttf", "NirmalaUI.ttf", "mangal.ttf"]
    elif language in _ARABIC_LANGS:
        candidates = ["truetype/noto/NotoNaskhArabic-Regular.ttf"]
        flat_candidates = ["NotoNaskhArabic-Regular.ttf", "arial.ttf"]
    else:
        candidates = [
            "truetype/dejavu/DejaVuSans-Bold.ttf",
            "truetype/noto/NotoSans-Bold.ttf",
            "NotoSans-Bold.ttf",
            "DejaVuSans-Bold.ttf",
        ]
        flat_candidates = ["DejaVuSans-Bold.ttf", "NotoSans-Bold.ttf", "DejaVuSans.ttf"]

    # Search Linux font dirs
    if system != "Windows":
        for font_dir in linux_font_dirs:
            if not font_dir.exists():
                continue
            # Try structured paths
            for candidate in candidates:
                p = font_dir / candidate
                if p.exists():
                    return str(p).replace("\\", "/")
            # Try flat search in all subdirs
            for candidate in flat_candidates:
                matches = list(font_dir.rglob(candidate))
                if matches:
                    return str(matches[0]).replace("\\", "/")

    # Windows fallback
    if win_fonts.exists():
        win_candidates = ["impact.ttf", "arialbd.ttf", "arial.ttf", "segoeui.ttf"]
        for font_name in win_candidates:
            p = win_fonts / font_name
            if p.exists():
                return str(p).replace("\\", "/")

    logger.warning("No suitable font found — captions will be rendered without custom font.")
    return ""


def _clean_caption_text(text: str) -> str:
    text = re.sub(r"\s+", " ", (text or "")).strip()
    # strip common quote/bracket artifacts
    text = text.strip("\"'[](){}<>").strip()
    return text[:220]


def _split_caption_lines(text: str, words_per_line: int = 6) -> list[str]:
    text = _clean_caption_text(text)
    if not text:
        return []
    words = text.split()
    lines = [" ".join(words[i : i + words_per_line]) for i in range(0, len(words), words_per_line)]
    return lines[:2]


def _escape_drawtext(text: str) -> str:
    # ffmpeg drawtext escaping for characters that commonly break filters
    return (
        (text or "")
        .replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "\\'")
        .replace(",", "\\,")
        .replace("[", "\\[")
        .replace("]", "\\]")
        .replace(";", "\\;")
        .replace("\n", "\\n")
        .replace("%", "%%")
    )


def _caption_block_drawtext(
    text: str,
    start: float,
    end: float,
    *,
    fontfile: str = "",
    fontsize: int = 52,
    x_expr: str = "(w-text_w)/2",
    y_expr: str = "h-(text_h*2)-180",
    line_spacing: int = 10,
    words_per_line: int = 6,
    with_background: bool = True,
) -> str:
    text = _clean_caption_text(text)
    if not text:
        return ""

    lines = _split_caption_lines(text, words_per_line=words_per_line)
    if not lines:
        return ""

    safe = _escape_drawtext("\n".join(lines))

    # Build font directive
    font_part = ""
    if fontfile:
        escaped_font = fontfile.replace("\\", "/").replace(":", "\\:")
        font_part = f"fontfile='{escaped_font}':"
    
    # Caption with dark background box for readability
    box_part = ""
    if with_background:
        box_part = "box=1:boxcolor=black@0.55:boxborderw=14:"

    return (
        "drawtext="
        f"{font_part}"
        f"text='{safe}':"
        f"fontcolor=white:fontsize={fontsize}:"
        "borderw=3:bordercolor=black@0.8:"
        f"{box_part}"
        f"line_spacing={line_spacing}:"
        f"x={x_expr}:y={y_expr}:"
        f"enable='between(t,{start:.2f},{end:.2f})'"
    )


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


def _caption_filters(
    clip_meta: dict[str, Any],
    transcript_segments: list[dict[str, Any]],
    fontfile: str = "",
) -> list[str]:
    """
    Produces ffmpeg drawtext filters for:
    - hook-first caption (first N seconds)
    - transcript-synced captions per segment
    """
    start = float(clip_meta["start_seconds"])
    end = float(clip_meta["end_seconds"])
    clip_len = max(0.1, end - start)

    filters: list[str] = []

    # Hook-first caption
    hook = str(clip_meta.get("hook", "")).strip()
    if hook:
        hook_end = min(4.5, clip_len)
        filters.append(
            _caption_block_drawtext(
                hook,
                0.0,
                hook_end,
                fontfile=fontfile,
                fontsize=58,
                y_expr="h-(text_h*2)-140",
                line_spacing=12,
                words_per_line=6,
                with_background=True,
            )
        )

    # Transcript captions
    for segment in transcript_segments:
        seg_start = float(segment.get("start", 0))
        seg_end = float(segment.get("end", seg_start))
        if seg_start >= end or seg_end <= start:
            continue

        text_raw = str(segment.get("text", "")).strip()
        if not text_raw:
            continue

        rel_start = max(0.0, seg_start - start)
        rel_end = max(rel_start + 0.1, min(clip_len, seg_end - start))

        # avoid too many overlapping captions for long segments
        if (rel_end - rel_start) > 4.5:
            rel_end = rel_start + 3.5

        filters.append(
            _caption_block_drawtext(
                text_raw,
                rel_start,
                rel_end,
                fontfile=fontfile,
                fontsize=52,
                y_expr="h-(text_h*2)-180",
                line_spacing=10,
                words_per_line=6,
                with_background=True,
            )
        )

    # drop empty/falsey
    return [f for f in filters if f]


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
        raise RuntimeError(f"ffmpeg failed with exit code {return_code}: {stderr[-1500:]}")
    return stderr


async def render_clip(
    video_path: str,
    clip_meta: dict[str, Any],
    transcript_segments: list[dict[str, Any]],
    output_dir: str,
    progress_cb: ProgressCallback | None = None,
    language: str = "en",
    caption_font: str = "",
) -> dict[str, Any]:
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    start = float(clip_meta["start_seconds"])
    end = float(clip_meta["end_seconds"])
    duration = max(0.1, end - start)

    stem = _slug(f"{clip_meta.get('title', 'clip')}-{int(start)}-{int(end)}")
    clip_path = output_path / f"{stem}.mp4"
    thumbnail_path = output_path / f"{stem}_thumb.jpg"

    # Discover the right font for this language
    fontfile = _discover_font(language, caption_font)
    if fontfile:
        logger.info(f"Using font: {fontfile} for language: {language}")

    # Cinematic motion parameters
    fade_in = min(0.4, duration / 3)
    fade_out = min(0.4, duration / 3)
    fade_out_start = max(0.0, duration - fade_out)
    total_frames = int(duration * 30)

    vf_filters: list[str] = [
        # Scale and crop to 9:16 vertical
        "scale=1080:1920:force_original_aspect_ratio=increase",
        "crop=1080:1920",
        # Smooth Ken Burns zoom: slowly zoom from 1.0x to 1.06x over the clip
        f"zoompan=z='min(1.0+0.06*on/{max(total_frames, 1)}\\,1.06)':"
        "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"d={total_frames}:s=1080x1920:fps=30",
        # Color grading: slightly boost saturation and contrast for punch
        "eq=saturation=1.15:contrast=1.05:brightness=0.02",
        # Subtle vignette for cinematic feel
        "vignette=PI/5",
        # Fade in and out
        f"fade=t=in:st=0:d={fade_in:.2f}",
        f"fade=t=out:st={fade_out_start:.2f}:d={fade_out:.2f}",
    ]

    # Add caption overlays
    vf_filters.extend(_caption_filters(clip_meta, transcript_segments, fontfile=fontfile))

    # Audio filters: normalize loudness
    af_filters = "loudnorm=I=-16:TP=-1.5:LRA=11"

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
        ",".join(vf_filters),
        "-af",
        af_filters,
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        "-r",
        "30",
        str(clip_path),
    ]
    await _run_ffmpeg(render_command, duration, progress_cb)

    # Thumbnail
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
        "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,eq=saturation=1.1:contrast=1.05",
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
        "clip_type": clip_meta.get("clip_type", "highlight"),
        "language": language,
    }
