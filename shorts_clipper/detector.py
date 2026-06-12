from __future__ import annotations

import json
from typing import Any

from .config import Config
from .llm_providers import AnthropicProvider, NvidiaAIProvider


class ViralMomentDetector:
    def __init__(self, config: Config) -> None:
        self.config = config
        self._client = None

    @property
    def client(self):
        if self._client is None:
            if not self.config.anthropic_api_key:
                raise RuntimeError("No Anthropic API key configured.")
            try:
                import anthropic
            except ImportError as exc:
                raise RuntimeError("anthropic is not installed. Run pip install -r requirements.txt.") from exc
            self._client = anthropic.Anthropic(api_key=self.config.anthropic_api_key)
        return self._client

    def _chat_provider(self):
        if self.config.ai_provider == "nvidia":
            return NvidiaAIProvider(
                api_key=self.config.nvidia_api_key,
                base_url=self.config.nvidia_base_url,
                model=self.config.nvidia_llm_model,
            )
        return AnthropicProvider(api_key=self.config.anthropic_api_key)

    def analyze_transcript(
        self,
        transcript_segments: list[dict[str, Any]],
        video_metadata: dict[str, Any],
        clip_duration_range: tuple[int, int] = (20, 60),
    ) -> list[dict[str, Any]]:
        has_remote_key = bool(self.config.nvidia_api_key if self.config.ai_provider == "nvidia" else self.config.anthropic_api_key)
        if not has_remote_key and self.config.mock_ai_when_unconfigured:
            return self._mock_analysis(transcript_segments, clip_duration_range)

        transcript_text = "\n".join(
            f"[{float(seg.get('start', 0)):.1f}s - {float(seg.get('end', 0)):.1f}s]: {seg.get('text', '')}"
            for seg in transcript_segments
        )
        min_duration, max_duration = clip_duration_range

        prompt = f"""Analyze this YouTube video transcript and identify the TOP 5 most viral-worthy moments for creating YouTube Shorts.

Video Title: {video_metadata.get('title', 'Untitled')}
Channel: {video_metadata.get('channel', 'Unknown')}
Duration: {video_metadata.get('duration', 0)}s

TRANSCRIPT WITH TIMESTAMPS:
{transcript_text}

For each viral moment, provide:
1. Start timestamp in seconds
2. End timestamp in seconds
3. Virality score from 1-100
4. Reason
5. Suggested title
6. Key hook

Rules:
- Clip duration must be between {min_duration} and {max_duration} seconds when enough transcript context exists.
- Moments must be understandable without the full video.
- Prefer strong reactions, surprising claims, punchlines, clear payoffs, and high-energy delivery.

Return ONLY a valid JSON array like:
[
  {{
    "start_time": 45.2,
    "end_time": 78.5,
    "virality_score": 92,
    "reason": "Unexpected reveal with a clear payoff.",
    "title": "The Moment Everything Changed",
    "hook": "Watch what happens after this line."
  }}
]"""

        viral_moments = self._chat_provider().complete_json(prompt, max_tokens=4000)
        return self._sanitize_moments(viral_moments, clip_duration_range)

    def _mock_analysis(
        self, transcript_segments: list[dict[str, Any]], clip_duration_range: tuple[int, int]
    ) -> list[dict[str, Any]]:
        if not transcript_segments:
            return []

        scored: list[tuple[int, dict[str, Any]]] = []
        signal_words = {"wait", "crazy", "insane", "secret", "never", "what", "why", "best", "worst", "actually"}
        for seg in transcript_segments:
            text = str(seg.get("text", ""))
            words = text.lower().split()
            duration = max(float(seg.get("end", 0)) - float(seg.get("start", 0)), 0.1)
            score = len(set(words) & signal_words) * 12 + min(len(words), 25) + int(len(words) / duration)
            scored.append((score, seg))

        scored.sort(key=lambda item: item[0], reverse=True)
        moments: list[dict[str, Any]] = []
        min_duration, max_duration = clip_duration_range

        for rank, (_, seg) in enumerate(scored[:5], 1):
            start = max(0.0, float(seg.get("start", 0)) - 3)
            end = min(start + max_duration, max(float(seg.get("end", start + min_duration)) + 8, start + min_duration))
            text = str(seg.get("text", "")).strip()
            moments.append(
                {
                    "start_time": round(start, 2),
                    "end_time": round(end, 2),
                    "virality_score": max(55, 90 - (rank * 6)),
                    "reason": "Mock ranking based on transcript density, pace, and hook-like words.",
                    "title": (text[:70] or "Standout Moment").rstrip(" ."),
                    "hook": text[:120] or "A strong moment from the source video.",
                }
            )

        return self._sanitize_moments(moments, clip_duration_range)

    def _sanitize_moments(
        self, moments: list[dict[str, Any]], clip_duration_range: tuple[int, int]
    ) -> list[dict[str, Any]]:
        _, max_duration = clip_duration_range
        clean: list[dict[str, Any]] = []
        for moment in moments:
            start = max(0.0, float(moment.get("start_time", 0)))
            end = max(start + 1, float(moment.get("end_time", start + max_duration)))
            if end - start > max_duration:
                end = start + max_duration
            clean.append(
                {
                    "start_time": round(start, 2),
                    "end_time": round(end, 2),
                    "virality_score": int(max(1, min(100, moment.get("virality_score", 50)))),
                    "reason": str(moment.get("reason", "")),
                    "title": str(moment.get("title", "Viral Moment"))[:100],
                    "hook": str(moment.get("hook", ""))[:240],
                }
            )
        return clean
