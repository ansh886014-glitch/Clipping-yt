from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class AgentDecision:
    agent: str
    status: str
    summary: str
    confidence: float
    payload: dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())


class ViralAgent:
    name = "Viral Agent"

    def evaluate(self, moments: list[dict[str, Any]]) -> AgentDecision:
        if not moments:
            return AgentDecision(self.name, "waiting", "Waiting for transcript moments.", 0.0)

        best = max(moments, key=lambda item: int(item.get("virality_score", 0)))
        score = int(best.get("virality_score", 0))
        return AgentDecision(
            self.name,
            "complete",
            f"Best moment scored {score}/100 with a strong standalone hook.",
            min(score / 100, 0.98),
            {"best_moment": best, "ranked_count": len(moments)},
        )


class EditingAgent:
    name = "Editing Agent"

    def plan(self, moment: dict[str, Any] | None) -> AgentDecision:
        if not moment:
            return AgentDecision(self.name, "waiting", "No moment selected for edit planning.", 0.0)

        score = int(moment.get("virality_score", 70))
        intensity = "high" if score >= 88 else "balanced"
        return AgentDecision(
            self.name,
            "ready",
            f"Prepared {intensity}-energy edit plan with captions, punch-in zooms, and vertical reframing.",
            0.86,
            {
                "timeline": [
                    {"track": "video", "effect": "auto_reframe", "strength": intensity},
                    {"track": "captions", "effect": "kinetic_subtitles", "style": "bold_center"},
                    {"track": "audio", "effect": "voice_cleanup", "strength": "medium"},
                    {"track": "video", "effect": "micro_zoom", "trigger": "hook_words"},
                ]
            },
        )


class PublishingAgent:
    name = "Publishing Agent"

    def schedule(self, clips: list[dict[str, Any]], auto_upload: bool) -> AgentDecision:
        if not clips:
            return AgentDecision(self.name, "waiting", "Waiting for rendered clips.", 0.0)

        mode = "auto-publish queue" if auto_upload else "manual review queue"
        return AgentDecision(
            self.name,
            "armed",
            f"Placed {len(clips)} clips into the {mode}.",
            0.82,
            {"clip_count": len(clips), "auto_upload": auto_upload},
        )


class AnalyticsAgent:
    name = "Analytics Agent"

    def forecast(self, moments: list[dict[str, Any]]) -> AgentDecision:
        if not moments:
            return AgentDecision(self.name, "waiting", "Waiting for viral scores.", 0.0)

        avg = sum(int(item.get("virality_score", 0)) for item in moments) / len(moments)
        low = round(avg * 2.8)
        high = round(avg * 13.4)
        return AgentDecision(
            self.name,
            "forecast",
            f"Projected reach range: {low}K - {high}K views across selected clips.",
            min(avg / 100, 0.94),
            {"average_score": round(avg, 1), "estimated_views": [low * 1000, high * 1000]},
        )


class GrowthAgent:
    name = "Growth Agent"

    def suggest(self, moment: dict[str, Any] | None) -> AgentDecision:
        hook = str((moment or {}).get("hook", "")).strip()
        seed = hook[:64] if hook else "The moment nobody saw coming"
        return AgentDecision(
            self.name,
            "ready",
            "Generated title, hook, and retention angle for the next publish pass.",
            0.8,
            {
                "titles": [
                    f"{seed}...",
                    "This changed the entire video",
                    "The clip everyone will replay",
                ],
                "retention_note": "Open with the payoff frame, then rewind into context inside the first 2 seconds.",
            },
        )


class CreatorAgentOrchestrator:
    def __init__(self, auto_upload: bool = False) -> None:
        self.viral = ViralAgent()
        self.editing = EditingAgent()
        self.publishing = PublishingAgent()
        self.analytics = AnalyticsAgent()
        self.growth = GrowthAgent()
        self.auto_upload = auto_upload

    def run_briefing(self, moments: list[dict[str, Any]], clips: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
        clips = clips or []
        best = max(moments, key=lambda item: int(item.get("virality_score", 0))) if moments else None
        decisions = [
            self.viral.evaluate(moments),
            self.editing.plan(best),
            self.publishing.schedule(clips, self.auto_upload),
            self.analytics.forecast(moments),
            self.growth.suggest(best),
        ]
        return [decision.__dict__ for decision in decisions]
