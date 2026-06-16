from __future__ import annotations

import json
import logging
from typing import Any

from .config import Config
from .llm_providers import NvidiaAIProvider, AnthropicProvider, OpenRouterProvider

logger = logging.getLogger(__name__)

EMOTIONS = {"shock", "laugh", "inspire", "controversy", "aww", "cringe", "facts"}
CLIP_TYPES = {"highlight", "quote", "reaction", "reveal", "tips"}


def _normalize_clip(moment: dict[str, Any], fallback_start: float = 0.0) -> dict[str, Any]:
    start = int(max(0, float(moment.get("start_seconds", moment.get("start_time", fallback_start)))))
    end = int(max(start + 15, float(moment.get("end_seconds", moment.get("end_time", start + 45)))))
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
        "why_viral": str(moment.get("why_viral", moment.get("reason", "")))[:400],
        "viral_score": max(1, min(100, int(moment.get("viral_score", moment.get("virality_score", 75))))),
        "emotion": emotion if emotion in EMOTIONS else "facts",
        "tags": tags or ["shorts", "viral", "youtube"],
        "clip_type": clip_type if clip_type in CLIP_TYPES else "highlight",
    }


def _build_detection_prompt(
    transcript_segments: list[dict[str, Any]],
    video_metadata: dict[str, Any],
    num_clips: int,
    clip_duration_range: tuple[int, int] = (20, 60),
) -> str:
    transcript_text = "\n".join(
        f"[{float(seg.get('start', 0)):.1f}s - {float(seg.get('end', 0)):.1f}s]: {seg.get('text', '')}"
        for seg in transcript_segments
    )
    min_dur, max_dur = clip_duration_range

    return f"""Analyze this YouTube video transcript and identify the TOP {num_clips} most viral-worthy moments for creating YouTube Shorts.

Video Title: {video_metadata.get('title', 'Untitled')}
Channel: {video_metadata.get('channel', 'Unknown')}
Duration: {video_metadata.get('duration', 0)}s

TRANSCRIPT WITH TIMESTAMPS:
{transcript_text}

For each viral moment, provide:
1. start_seconds — Start timestamp in seconds
2. end_seconds — End timestamp in seconds
3. viral_score — Virality score from 1-100
4. why_viral — Reason this moment would go viral
5. title — Suggested short title (max 100 chars)
6. hook — The most powerful, attention-grabbing opening hook line (max 180 chars)
7. emotion — One of: shock, laugh, inspire, controversy, aww, cringe, facts
8. tags — Array of 3-6 hashtag strings (without #)
9. clip_type — One of: highlight, quote, reaction, reveal, tips

Rules:
- Clip duration must be between {min_dur} and {max_dur} seconds.
- Moments must be understandable without the full video.
- Prefer strong reactions, surprising claims, punchlines, clear payoffs, and high-energy delivery.
- Focus heavily on identifying the most powerful hooks that will stop viewers from scrolling.
- Return ONLY a valid JSON array, no markdown fences, no explanation.

Return ONLY a valid JSON array like:
[
  {{
    "start_seconds": 45,
    "end_seconds": 78,
    "viral_score": 92,
    "why_viral": "Unexpected reveal with a clear payoff.",
    "title": "The Moment Everything Changed",
    "hook": "Watch what happens after this line.",
    "emotion": "shock",
    "tags": ["viral", "shocking", "reveal"],
    "clip_type": "reveal"
  }}
]"""


def _mock_viral_moments(transcript_segments: list[dict[str, Any]], num_clips: int) -> list[dict[str, Any]]:
    """Fallback mock detection using transcript density and signal words."""
    if not transcript_segments:
        transcript_segments = [{"start": 0, "end": 45, "text": "Untitled highlight"}]

    signal_words = {"wait", "crazy", "insane", "secret", "never", "what", "why",
                    "best", "worst", "actually", "unbelievable", "amazing", "shocking"}

    scored: list[tuple[int, dict[str, Any]]] = []
    for seg in transcript_segments:
        text = str(seg.get("text", ""))
        words = text.lower().split()
        duration = max(float(seg.get("end", 0)) - float(seg.get("start", 0)), 0.1)
        score = len(set(words) & signal_words) * 15 + min(len(words), 30) + int(len(words) / duration * 2)
        scored.append((score, seg))

    scored.sort(key=lambda item: item[0], reverse=True)
    moments: list[dict[str, Any]] = []

    for rank, (_, seg) in enumerate(scored[:num_clips], 1):
        start = max(0, int(float(seg.get("start", 0))) - 3)
        end = max(start + 20, min(start + 55, int(float(seg.get("end", start + 30))) + 10))
        text = str(seg.get("text", "")).strip()
        moments.append(
            _normalize_clip(
                {
                    "title": text[:72] or f"Viral Moment {rank}",
                    "start_seconds": start,
                    "end_seconds": end,
                    "hook": text[:160] or "This is the moment to watch.",
                    "why_viral": f"Ranked #{rank} by transcript density and viral signal words.",
                    "viral_score": max(55, 92 - (rank * 7)),
                    "emotion": "facts",
                    "tags": ["shorts", "viral", "creator", "clip"],
                    "clip_type": "highlight",
                }
            )
        )
    return moments


def _ai_detect(
    config: Config,
    transcript_segments: list[dict[str, Any]],
    video_metadata: dict[str, Any],
    num_clips: int,
) -> list[dict[str, Any]]:
    """Use configured LLM provider for real viral detection with chunking."""
    if config.ai_provider == "nvidia":
        provider = NvidiaAIProvider(
            api_key=config.nvidia_api_key,
            base_url=config.nvidia_base_url,
            model=config.nvidia_llm_model,
        )
    elif config.ai_provider == "openrouter":
        provider = OpenRouterProvider(api_key=config.openrouter_api_key)
    else:
        provider = AnthropicProvider(api_key=config.anthropic_api_key)

    chunk_duration = 25 * 60  # 25 minutes
    chunks = []
    current_chunk = []
    
    if not transcript_segments:
        return []

    current_chunk_start = float(transcript_segments[0].get('start', 0))
    for seg in transcript_segments:
        if (float(seg.get('end', 0)) - current_chunk_start) > chunk_duration:
            chunks.append(current_chunk)
            current_chunk = [seg]
            current_chunk_start = float(seg.get('start', 0))
        else:
            current_chunk.append(seg)
    if current_chunk:
        chunks.append(current_chunk)

    all_raw_moments = []
    for chunk in chunks:
        prompt = _build_detection_prompt(
            chunk, video_metadata, num_clips, config.clip_duration_range
        )
        try:
            raw_moments = provider.complete_json(prompt, max_tokens=4000)
            if isinstance(raw_moments, list):
                all_raw_moments.extend(raw_moments)
        except Exception as e:
            logger.warning(f"Failed to detect viral moments in chunk: {e}")

    if not all_raw_moments:
        logger.warning("LLM returned no moments, falling back to mock.")
        return _mock_viral_moments(transcript_segments, num_clips)

    normalized = [_normalize_clip(m) for m in all_raw_moments]
    normalized.sort(key=lambda x: x["viral_score"], reverse=True)
    
    # Return top num_clips, or up to 10 max dynamically if we have many good clips from chunks
    max_return = max(num_clips, min(10, len(normalized)))
    return normalized[:max_return]


async def detect_viral_moments(
    transcript_segments: list[dict[str, Any]],
    video_metadata: dict[str, Any],
    num_clips: int = 4,
    config: Config | None = None,
) -> list[dict[str, Any]]:
    """Detect viral moments using AI when configured, otherwise fall back to mock."""
    import asyncio

    if config is None:
        logger.info("No config provided, using mock viral detection.")
        return _mock_viral_moments(transcript_segments, num_clips)

    # Check if a real AI key is available
    if config.ai_provider == "nvidia":
        has_key = bool(config.nvidia_api_key)
    elif config.ai_provider == "openrouter":
        has_key = bool(config.openrouter_api_key)
    else:
        has_key = bool(config.anthropic_api_key)

    if not has_key:
        if config.mock_ai_when_unconfigured:
            logger.info("No AI API key configured. Using mock viral detection (set mock_ai_when_unconfigured=false to error instead).")
            return _mock_viral_moments(transcript_segments, num_clips)
        raise RuntimeError(
            f"No API key configured for provider '{config.ai_provider}'. "
            "Set NVIDIA_API_KEY or ANTHROPIC_API_KEY, or enable mock_ai_when_unconfigured."
        )

    # Run AI detection in a thread to avoid blocking the event loop
    loop = asyncio.get_running_loop()
    try:
        logger.info(f"Running real AI viral detection via {config.ai_provider}...")
        moments = await loop.run_in_executor(
            None, _ai_detect, config, transcript_segments, video_metadata, num_clips
        )
        logger.info(f"AI detected {len(moments)} viral moments.")
        return moments
    except Exception as exc:
        logger.error(f"AI viral detection failed: {exc}")
        if config.mock_ai_when_unconfigured:
            logger.info("Falling back to mock viral detection.")
            return _mock_viral_moments(transcript_segments, num_clips)
        raise
