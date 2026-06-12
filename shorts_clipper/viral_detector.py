from __future__ import annotations

import json
from typing import Any

from anthropic import AsyncAnthropic

from .config import settings


EMOTIONS = {"shock", "laugh", "inspire", "controversy", "aww", "cringe", "facts"}
CLIP_TYPES = {"highlight", "quote", "reaction", "reveal", "tips"}


def _format_time(seconds: float) -> str:
    seconds = max(0, int(seconds))
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


def _normalize_clip(moment: dict[str, Any], fallback_start: float = 0.0) -> dict[str, Any]:
    start = int(max(0, float(moment.get("start_seconds", fallback_start))))
    end = int(max(start + 15, float(moment.get("end_seconds", start + 45))))
    if end - start > 90:
        end = start + 90
    tags = moment.get("tags") or []
    tags = [str(tag).strip().lstrip("#") for tag in tags if str(tag).strip()][:6]
    emotion = str(moment.get("emotion", "facts")).lower()
    clip_type = str(moment.get("clip_type", "highlight")).lower()
    return {
        "title": str(moment.get("title", "Viral Moment"))[:100],
        "start_seconds": start,
        "end_seconds": end,
        "hook": str(moment.get("hook", ""))[:180],
        "why_viral": str(moment.get("why_viral", ""))[:400],
        "viral_score": max(1, min(100, int(moment.get("viral_score", 75)))),
        "emotion": emotion if emotion in EMOTIONS else "facts",
        "tags": tags or ["shorts", "viral", "youtube"],
        "clip_type": clip_type if clip_type in CLIP_TYPES else "highlight",
    }


def mock_viral_moments(transcript_segments: list[dict[str, Any]], num_clips: int) -> list[dict[str, Any]]:
    if not transcript_segments:
        transcript_segments = [{"start": 0, "end": 45, "text": "Untitled highlight"}]
    step = max(1, len(transcript_segments) // max(1, num_clips))
    selected = transcript_segments[::step][:num_clips]
    moments: list[dict[str, Any]] = []
    for index, segment in enumerate(selected, 1):
        start = max(0, int(float(segment.get("start", 0))) - 2)
        end = max(start + 15, min(start + 45, int(float(segment.get("end", start + 30))) + 8))
        text = str(segment.get("text", "")).strip()
        moments.append(
            _normalize_clip(
                {
                    "title": text[:72] or f"Viral Moment {index}",
                    "start_seconds": start,
                    "end_seconds": end,
                    "hook": text[:160] or "This is the moment to watch.",
                    "why_viral": "Mock fallback selected an evenly spaced transcript moment.",
                    "viral_score": 75,
                    "emotion": "facts",
                    "tags": ["shorts", "viral", "creator", "clip"],
                    "clip_type": "highlight",
                }
            )
        )
    return moments


async def detect_viral_moments(
    transcript_segments: list[dict[str, Any]],
    video_metadata: dict[str, Any],
    num_clips: int = 4,
) -> list[dict[str, Any]]:
    if not settings.anthropic_api_key:
        return mock_viral_moments(transcript_segments, num_clips)

    transcript_lines = [
        f"[{_format_time(float(segment.get('start', 0)))}] {str(segment.get('text', '')).strip()}"
        for segment in transcript_segments
        if str(segment.get("text", "")).strip()
    ]
    transcript = "\n".join(transcript_lines)[:12000]
    if not transcript:
        return mock_viral_moments(transcript_segments, num_clips)

    system = """You are a viral short-form video strategist. Return ONLY valid JSON with no markdown.
Return a JSON array where each item has this exact schema:
{
  "title": "Catchy title for the Short",
  "start_seconds": 42,
  "end_seconds": 87,
  "hook": "Opening line to show as caption",
  "why_viral": "Brief explanation",
  "viral_score": 91,
  "emotion": "shock|laugh|inspire|controversy|aww|cringe|facts",
  "tags": ["tag1", "tag2", "tag3", "tag4"],
  "clip_type": "highlight|quote|reaction|reveal|tips"
}
Each clip must be 15 to 90 seconds long."""
    user = f"""Find the top {num_clips} viral-worthy moments.

Video title: {video_metadata.get('title', 'Untitled')}
Description: {str(video_metadata.get('description', ''))[:2000]}

Transcript:
{transcript}"""

    client = AsyncAnthropic(api_key=settings.anthropic_api_key)
    response = await client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1500,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    content = "".join(block.text for block in response.content if getattr(block, "type", "") == "text")
    try:
        raw = json.loads(content)
    except json.JSONDecodeError as exc:
        raise ValueError("Claude returned invalid JSON for viral moments.") from exc
    if not isinstance(raw, list):
        raise ValueError("Claude viral moment response must be a JSON array.")
    return [_normalize_clip(moment) for moment in raw[:num_clips]]
