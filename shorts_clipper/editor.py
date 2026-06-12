from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .config import CaptionStyle, OutputResolution


def safe_slug(value: str, fallback: str = "clip") -> str:
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", value.strip()).strip("-")
    return slug[:80] or fallback


class VideoEditor:
    def __init__(
        self,
        output_dir: str = "clips",
        caption_style: CaptionStyle | None = None,
        output_resolution: OutputResolution | None = None,
    ) -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.caption_style = caption_style or CaptionStyle()
        self.output_resolution = output_resolution or OutputResolution()

    def create_short(
        self,
        video_path: str,
        start_time: float,
        end_time: float,
        captions: list[dict[str, Any]] | None = None,
        title: str = "clip",
    ) -> str:
        try:
            import cv2
            import numpy as np
            from moviepy.editor import CompositeVideoClip, VideoFileClip
            from moviepy.video.fx.all import crop, resize
        except ImportError as exc:
            raise RuntimeError("moviepy, opencv-python, and numpy are required for editing.") from exc

        clip = VideoFileClip(video_path).subclip(start_time, end_time)
        try:
            original_width, original_height = clip.size
            target_width = self.output_resolution.width
            target_height = self.output_resolution.height
            target_ratio = target_width / target_height
            current_ratio = original_width / original_height

            if current_ratio > target_ratio:
                new_width = int(original_height * target_ratio)
                x1 = max(0, (original_width - new_width) // 2)
                clip = crop(clip, x1=x1, width=new_width)
            elif current_ratio < target_ratio:
                new_height = int(original_width / target_ratio)
                y1 = max(0, (original_height - new_height) // 2)
                clip = crop(clip, y1=y1, height=new_height)

            clip = resize(clip, newsize=(target_width, target_height))

            def color_boost(frame):
                hsv = cv2.cvtColor(frame, cv2.COLOR_RGB2HSV).astype(np.float32)
                hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 1.15, 0, 255)
                hsv[:, :, 2] = np.clip(hsv[:, :, 2] * 1.04, 0, 255)
                return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB)

            clip = clip.fl_image(color_boost)
            if captions:
                clip = self.add_captions(clip, captions)

            output_path = self.output_dir / f"{safe_slug(title)}.mp4"
            clip.write_videofile(
                str(output_path),
                codec="libx264",
                audio_codec="aac",
                fps=30,
                preset="fast",
                threads=4,
            )
            return str(output_path)
        finally:
            clip.close()

    def add_captions(self, clip, caption_segments: list[dict[str, Any]]):
        try:
            from moviepy.editor import CompositeVideoClip, TextClip
        except ImportError as exc:
            raise RuntimeError("moviepy is required for captions.") from exc

        caption_clips = []
        style = self.caption_style

        for segment in caption_segments:
            text = str(segment.get("text", "")).strip()
            if not text:
                continue

            txt_clip = TextClip(
                text,
                fontsize=style.fontsize,
                color=style.color,
                font="Arial-Bold",
                stroke_color=style.stroke_color,
                stroke_width=style.stroke_width,
                method="caption",
                size=(int(clip.w * 0.86), None),
                align="center",
            )
            txt_clip = (
                txt_clip.set_position(("center", int(clip.h * 0.72)))
                .set_start(float(segment["start"]))
                .set_duration(max(0.1, float(segment["end"]) - float(segment["start"])))
            )
            caption_clips.append(txt_clip)

        return CompositeVideoClip([clip] + caption_clips)

    def generate_auto_captions(
        self, transcript_segments: list[dict[str, Any]], clip_start: float, clip_end: float
    ) -> list[dict[str, Any]]:
        captions: list[dict[str, Any]] = []

        for seg in transcript_segments:
            seg_start = float(seg.get("start", 0))
            seg_end = float(seg.get("end", seg_start))
            if seg_start < clip_end and seg_end > clip_start:
                captions.append(
                    {
                        "text": str(seg.get("text", "")).strip(),
                        "start": max(0.0, seg_start - clip_start),
                        "end": min(clip_end - clip_start, seg_end - clip_start),
                    }
                )

        return captions
