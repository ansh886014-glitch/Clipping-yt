from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, field_validator

try:
    from pydantic_settings import BaseSettings
except ImportError:
    # Fallback for restricted environments where pydantic-settings cannot be installed.
    BaseSettings = BaseModel


class Settings(BaseSettings):
    anthropic_api_key: str = Field(default="", alias="ANTHROPIC_API_KEY")
    openrouter_api_key: str = Field(default="", alias="OPENROUTER_API_KEY")
    api_key: str = Field(default="", alias="API_KEY")
    youtube_client_secrets_path: str = Field(default="client_secret.json", alias="YOUTUBE_CLIENT_SECRETS_PATH")

    youtube_category_id: str = Field(default="22", alias="YOUTUBE_CATEGORY_ID")

    download_dir: str = Field(default="downloads", alias="DOWNLOAD_DIR")
    clips_dir: str = Field(default="clips", alias="CLIPS_DIR")
    audio_dir: str = Field(default="audio", alias="AUDIO_DIR")

    whisper_model: str = Field(default="base", alias="WHISPER_MODEL")
    whisper_device: str = Field(default="cpu", alias="WHISPER_DEVICE")
    privacy_status: str = Field(default="private", alias="PRIVACY_STATUS")

    default_num_clips: int = Field(default=4, alias="DEFAULT_NUM_CLIPS")
    max_video_duration_secs: int = Field(default=14400, alias="MAX_VIDEO_DURATION_SECS")

    cors_origins: list[str] = Field(default_factory=lambda: ["*"], alias="CORS_ORIGINS")
    port: int = Field(default=8000, alias="PORT")

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> list[str]:
        if value is None or value == "":
            return ["*"]
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()] or ["*"]
        if isinstance(value, list):
            return [str(origin).strip() for origin in value if str(origin).strip()] or ["*"]
        return ["*"]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        populate_by_name = True


settings = Settings()


@dataclass
class CaptionStyle:
    fontsize: int = 60
    color: str = "white"
    stroke_color: str = "black"
    stroke_width: int = 3


@dataclass
class OutputResolution:
    width: int = 1080
    height: int = 1920


@dataclass
class Config:
    anthropic_api_key: str = ""
    openrouter_api_key: str = ""
    api_key: str = ""
    ai_provider: str = "openrouter"
    nvidia_api_key: str = ""
    nvidia_base_url: str = "https://integrate.api.nvidia.com/v1"
    nvidia_llm_model: str = "deepseek-ai/deepseek-v4-pro"
    nvidia_vision_model: str = "google/gemma-4-31b-it"
    youtube_oauth_client_secret: str = "client_secret.json"
    max_clips_per_video: int = 5
    clip_duration_range: tuple[int, int] = (20, 60)
    auto_upload: bool = False
    privacy_status: str = "private"

    # YouTube upload settings
    youtube_category_id: str = "22"
    made_for_kids: bool = False

    download_dir: str = "downloads"
    output_dir: str = "clips"
    database_path: str = "data/clipper.sqlite3"
    database_url: str = ""
    frontend_origin: str = "http://127.0.0.1:3000"
    whisper_model: str = "base"
    mock_ai_when_unconfigured: bool = True
    caption_language: str = ""  # Empty = auto-detect. ISO 639-1 code (en, hi, es, ja, etc.)
    caption_font: str = ""  # Empty = auto-discover system font
    caption_style: dict[str, Any] = None
    output_resolution: dict[str, Any] = None

    def __post_init__(self):
        if self.caption_style is None:
            self.caption_style = {"fontsize": 60, "color": "white", "stroke_color": "black", "stroke_width": 3}
        if self.output_resolution is None:
            self.output_resolution = {"width": 1080, "height": 1920}


def apply_config_to_settings(config: Config) -> None:
    settings.anthropic_api_key = config.anthropic_api_key
    settings.youtube_client_secrets_path = config.youtube_oauth_client_secret
    settings.download_dir = config.download_dir
    settings.clips_dir = config.output_dir
    settings.whisper_model = config.whisper_model
    settings.privacy_status = config.privacy_status

    # YouTube upload settings
    settings.youtube_category_id = getattr(config, "youtube_category_id", "22")

    frontend_origins = [config.frontend_origin, "http://localhost:3000", "http://127.0.0.1:3000"]
    settings.cors_origins = list(dict.fromkeys(origin for origin in frontend_origins if origin))


def load_config(config_path: str = "config.json") -> Config:
    """Load configuration from JSON file, with fallback to environment variables."""
    config_file = Path(config_path)

    if config_file.exists():
        with open(config_file, "r", encoding="utf-8") as f:
            config_data = json.load(f)
    else:
        config_data = {}

    # Override with environment variables if available
    from os import getenv

    config = Config(
        anthropic_api_key=config_data.get("anthropic_api_key", "") or getenv("ANTHROPIC_API_KEY", ""),
        openrouter_api_key=config_data.get("openrouter_api_key", "") or getenv("OPENROUTER_API_KEY", ""),
        api_key=config_data.get("api_key", "") or getenv("API_KEY", ""),
        ai_provider=config_data.get("ai_provider", "openrouter"),
        nvidia_api_key=config_data.get("nvidia_api_key", "") or getenv("NVIDIA_API_KEY", ""),
        nvidia_base_url=config_data.get("nvidia_base_url", "https://integrate.api.nvidia.com/v1"),
        nvidia_llm_model=config_data.get("nvidia_llm_model", "deepseek-ai/deepseek-v4-pro"),
        nvidia_vision_model=config_data.get("nvidia_vision_model", "google/gemma-4-31b-it"),
        youtube_oauth_client_secret=config_data.get("youtube_oauth_client_secret", "client_secret.json"),
        max_clips_per_video=config_data.get("max_clips_per_video", 5),
        clip_duration_range=tuple(config_data.get("clip_duration_range", [20, 60])),
        auto_upload=config_data.get("auto_upload", False),
        privacy_status=config_data.get("privacy_status", "private"),
        youtube_category_id=str(config_data.get("youtube_category_id", "22")),
        made_for_kids=bool(config_data.get("made_for_kids", False)),
        download_dir=config_data.get("download_dir", "downloads"),
        output_dir=config_data.get("output_dir", "clips"),
        database_path=config_data.get("database_path", "data/clipper.sqlite3"),
        database_url=config_data.get("database_url", ""),
        frontend_origin=config_data.get("frontend_origin", "http://127.0.0.1:3000"),
        whisper_model=config_data.get("whisper_model", "base"),
        mock_ai_when_unconfigured=config_data.get("mock_ai_when_unconfigured", True),
        caption_language=config_data.get("caption_language", "") or getenv("CAPTION_LANGUAGE", ""),
        caption_font=config_data.get("caption_font", "") or getenv("CAPTION_FONT", ""),
        caption_style=config_data.get("caption_style"),
        output_resolution=config_data.get("output_resolution"),
    )
    apply_config_to_settings(config)
    return config
