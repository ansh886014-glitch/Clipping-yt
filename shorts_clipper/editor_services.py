from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class TimelineClip:
    id: str
    source_path: str
    start: float
    end: float
    track: str = "video"
    effects: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class TimelineProject:
    id: str
    title: str
    aspect_ratio: str = "9:16"
    tracks: dict[str, list[TimelineClip]] = field(default_factory=lambda: {"video": [], "captions": [], "audio": []})


class TimelineEditor:
    """Planning layer for the future nonlinear editor.

    The current renderer still uses MoviePy/FFmpeg through VideoEditor. This
    service creates structured edit plans that can be rendered progressively as
    the editor matures.
    """

    def create_project(self, project_id: str, title: str) -> TimelineProject:
        return TimelineProject(id=project_id, title=title)

    def add_clip(self, project: TimelineProject, clip: TimelineClip) -> TimelineProject:
        project.tracks.setdefault(clip.track, []).append(clip)
        return project

    def auto_cut_plan(self, transcript_segments: list[dict[str, Any]]) -> list[dict[str, Any]]:
        cuts: list[dict[str, Any]] = []
        for segment in transcript_segments:
            text = str(segment.get("text", "")).strip()
            if not text:
                continue
            start = float(segment.get("start", 0))
            end = float(segment.get("end", start))
            words = text.split()
            pace = len(words) / max(end - start, 0.1)
            if pace >= 2.8 or any(token.lower() in {"wait", "secret", "crazy", "never"} for token in words):
                cuts.append({"start": max(0, start - 0.25), "end": end + 0.4, "reason": "high_pace_or_hook"})
        return cuts

    def silence_removal_plan(self, transcript_segments: list[dict[str, Any]], max_gap: float = 0.75) -> list[dict[str, Any]]:
        removals: list[dict[str, Any]] = []
        previous_end = 0.0
        for segment in transcript_segments:
            start = float(segment.get("start", 0))
            if start - previous_end > max_gap:
                removals.append({"start": previous_end, "end": start, "reason": "silent_gap"})
            previous_end = float(segment.get("end", start))
        return removals

    def zoom_effect_plan(self, moments: list[dict[str, Any]]) -> list[dict[str, Any]]:
        effects: list[dict[str, Any]] = []
        for moment in moments:
            score = int(moment.get("virality_score", 0))
            if score >= 85:
                effects.append(
                    {
                        "start": float(moment.get("start_time", 0)),
                        "end": min(float(moment.get("start_time", 0)) + 2.2, float(moment.get("end_time", 0))),
                        "effect": "punch_in_zoom",
                        "scale": 1.08,
                    }
                )
        return effects
