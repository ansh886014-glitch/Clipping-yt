from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Protocol


class ChatProvider(Protocol):
    def complete_json(self, prompt: str, max_tokens: int = 4096) -> Any:
        ...


@dataclass
class NvidiaAIProvider:
    api_key: str
    base_url: str = "https://integrate.api.nvidia.com/v1"
    model: str = "deepseek-ai/deepseek-v4-pro"
    temperature: float = 0.7
    top_p: float = 0.95

    def complete_json(self, prompt: str, max_tokens: int = 4096) -> Any:
        if not self.api_key:
            raise RuntimeError("NVIDIA_API_KEY is not configured.")
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise RuntimeError("openai is required for NVIDIA NIM-compatible chat completions.") from exc

        client = OpenAI(base_url=self.base_url, api_key=self.api_key)
        completion = client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": "You are a precise viral-video analysis engine. Return only valid JSON.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=self.temperature,
            top_p=self.top_p,
            max_tokens=max_tokens,
            extra_body={"chat_template_kwargs": {"thinking": False}},
        )
        content = completion.choices[0].message.content or "[]"
        return json.loads(_strip_json_fence(content))


@dataclass
class AnthropicProvider:
    api_key: str
    model: str = "claude-sonnet-4-20250514"

    def complete_json(self, prompt: str, max_tokens: int = 4096) -> Any:
        if not self.api_key:
            raise RuntimeError("Anthropic API key is not configured.")
        try:
            import anthropic
        except ImportError as exc:
            raise RuntimeError("anthropic is required for Claude completions.") from exc

        client = anthropic.Anthropic(api_key=self.api_key)
        response = client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        content = response.content[0].text
        return json.loads(_strip_json_fence(content))


@dataclass
class OpenRouterProvider:
    api_key: str
    base_url: str = "https://openrouter.ai/api/v1"
    model: str = "google/gemma-4-31b-it:free"
    temperature: float = 0.7
    top_p: float = 0.95

    def complete_json(self, prompt: str, max_tokens: int = 4096) -> Any:
        if not self.api_key:
            raise RuntimeError("OPENROUTER_API_KEY is not configured.")
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise RuntimeError("openai is required for OpenRouter chat completions.") from exc

        client = OpenAI(base_url=self.base_url, api_key=self.api_key)
        completion = client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": "You are a precise viral-video analysis engine. Return only valid JSON.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=self.temperature,
            top_p=self.top_p,
            max_tokens=max_tokens,
        )
        content = completion.choices[0].message.content or "[]"
        return json.loads(_strip_json_fence(content))


def _strip_json_fence(content: str) -> str:
    return content.replace("```json", "").replace("```", "").strip()
