from __future__ import annotations

import inspect
import logging
import shutil
from typing import Any, Callable

from .clip_renderer import render_clip
from .config import Config
from .downloader import download_video
from .transcriber import transcribe
from .uploader import upload_to_youtube
from .viral_detector import detect_viral_moments
from .storage import JobStore as StorageJobStore

logger = logging.getLogger(__name__)

STATUS_VALUES: dict[str, str] = {
    "downloading": "downloading",
    "transcribing": "transcribing",
    "detecting": "detecting",
    "rendering": "rendering",
    "uploading": "uploading",
    "done": "done",
    "failed": "failed",
}

ProgressCallback = Callable[[str, str, int], Any]


async def _progress(progress_cb: ProgressCallback, status: str, message: str, pct: int) -> None:
    result = progress_cb(status, message, max(0, min(100, int(pct))))
    if inspect.isawaitable(result):
        await result


async def run_pipeline(
    url: str,
    num_clips: int,
    upload: bool,
    progress_cb: ProgressCallback,
    download_dir: str = "downloads",
    clips_dir: str = "clips",
    clip_duration_range: tuple[int, int] = (20, 60),
    config: Config | None = None,
    language: str = "",
) -> dict[str, Any]:
    video_metadata: dict[str, Any] | None = None
    rendered_clips: list[dict[str, Any]] = []

    desired_min, desired_max = clip_duration_range

    try:
        await _progress(progress_cb, STATUS_VALUES["downloading"], "Downloading source video", 2)
        video_metadata = await download_video(
            url,
            download_dir,
            lambda pct, msg: progress_cb(
                STATUS_VALUES["downloading"],
                msg,
                max(2, min(19, int(pct * 0.18) + 2)),
            ),
        )
        await _progress(progress_cb, STATUS_VALUES["downloading"], "Download complete", 20)

        # Transcribe with language support
        transcript_result = await transcribe(
            video_metadata["audio_path"],
            lambda pct, msg: progress_cb(
                STATUS_VALUES["transcribing"],
                msg,
                20 + int(pct * 0.2),
            ),
            language=language,
        )
        transcript = transcript_result["segments"]
        detected_language = transcript_result["language"]
        logger.info(f"Transcription complete. Detected language: {detected_language}, segments: {len(transcript)}")
        await _progress(progress_cb, STATUS_VALUES["transcribing"], f"Transcription complete ({detected_language})", 40)

        # Detect viral moments — uses real AI when configured, mock otherwise
        await _progress(progress_cb, STATUS_VALUES["detecting"], "Detecting viral moments", 42)
        moments = await detect_viral_moments(transcript, video_metadata, num_clips, config=config)
        await _progress(progress_cb, STATUS_VALUES["detecting"], f"Detected {len(moments)} viral moments", 50)

        ffmpeg_available = shutil.which("ffmpeg") is not None
        total = max(1, len(moments))
        caption_font = getattr(config, "caption_font", "") if config else ""

        for index, moment in enumerate(moments, 1):
            moment_start = float(moment["start_seconds"])
            moment_end = float(moment["end_seconds"])
            moment_dur = max(0.1, moment_end - moment_start)

            normalized_moment = dict(moment)
            if moment_dur < desired_min:
                normalized_moment["end_seconds"] = moment_start + desired_min
            elif moment_dur > desired_max:
                normalized_moment["end_seconds"] = moment_start + desired_max

            base = 50 + int(((index - 1) / total) * 40)
            await _progress(
                progress_cb,
                STATUS_VALUES["rendering"],
                f"Processing clip {index} of {total}",
                base,
            )

            if not ffmpeg_available:
                rendered_clips.append(
                    {
                        "clip_path": None,
                        "clip_url": None,
                        "thumbnail_path": None,
                        "thumbnail_url": None,
                        "duration": round(
                            max(
                                0.1,
                                float(normalized_moment["end_seconds"]) - float(normalized_moment["start_seconds"]),
                            ),
                            2,
                        ),
                        "title": moment.get("title", "Viral Moment"),
                        "file_size_mb": None,
                        "moment_data": {
                            "start_time": float(normalized_moment["start_seconds"]),
                            "end_time": float(normalized_moment["end_seconds"]),
                            "virality_score": moment["viral_score"],
                            "reason": moment.get("why_viral", ""),
                            "title": moment.get("title", "Viral Moment"),
                            "hook": moment.get("hook", ""),
                        },
                        "tags": moment.get("tags", []),
                        "emotion": moment.get("emotion", "facts"),
                        "clip_type": moment.get("clip_type", "highlight"),
                        "upload_status": "skipped",
                        "render_status": "skipped_no_ffmpeg",
                        "language": detected_language,
                    }
                )
                await _progress(
                    progress_cb,
                    STATUS_VALUES["rendering"],
                    f"Prepared metadata for clip {index} of {total}",
                    50 + int((index / total) * 40),
                )
                continue

            clip_render = await render_clip(
                video_metadata["video_path"],
                normalized_moment,
                transcript,
                clips_dir,
                lambda pct, msg, i=index: progress_cb(
                    STATUS_VALUES["rendering"],
                    f"{msg} {i} of {total}",
                    50 + int((((i - 1) + (pct / 100)) / total) * 40),
                ),
                language=detected_language,
                caption_font=caption_font,
            )

            clip = {
                **clip_render,
                "moment_data": {
                    "start_time": float(normalized_moment["start_seconds"]),
                    "end_time": float(normalized_moment["end_seconds"]),
                    "virality_score": moment["viral_score"],
                    "reason": moment.get("why_viral", ""),
                    "title": moment.get("title", "Viral Moment"),
                    "hook": moment.get("hook", ""),
                },
                "title": moment.get("title", "Viral Moment"),
                "tags": moment.get("tags", []),
                "emotion": moment.get("emotion", "facts"),
                "clip_type": moment.get("clip_type", "highlight"),
                "upload_status": "local",
            }
            rendered_clips.append(clip)
            await _progress(
                progress_cb,
                STATUS_VALUES["rendering"],
                f"Rendered clip {index} of {total}",
                50 + int((index / total) * 40),
            )

        if upload:
            for index, clip in enumerate(rendered_clips, 1):
                try:
                    pct = 90 + int(((index - 1) / max(1, len(rendered_clips))) * 10)
                    await _progress(
                        progress_cb,
                        STATUS_VALUES["uploading"],
                        f"Uploading clip {index}",
                        pct,
                    )
                    upload_result = await upload_to_youtube(
                        clip["clip_path"],
                        clip["title"],
                        clip["moment_data"].get("reason", ""),
                        clip.get("tags", []),
                        clip.get("thumbnail_path"),
                    )
                    clip.update(upload_result)
                    clip["upload_status"] = upload_result.get("status", "uploaded")
                except Exception as exc:
                    raise RuntimeError(f"upload step failed for clip {index}: {exc}") from exc

        await _progress(progress_cb, STATUS_VALUES["done"], "Pipeline complete", 100)
        return {
            "original_video": {
                "title": video_metadata.get("title", "Untitled video"),
                "channel": video_metadata.get("channel", ""),
                "duration": int(video_metadata.get("duration") or 0),
                "thumbnail": video_metadata.get("thumbnail_url", ""),
                "webpage_url": video_metadata.get("webpage_url", url),
            },
            "clips": rendered_clips,
            "detected_language": detected_language,
        }
    except Exception:
        # Cleanup downloaded artifacts
        if video_metadata:
            from pathlib import Path

            for key in ("video_path", "audio_path"):
                path = Path(str(video_metadata.get(key, "")))
                if path.exists():
                    try:
                        path.unlink()
                    except OSError:
                        pass
        raise


class ShortsClipperPipeline:
    def __init__(self, config: Config, store: StorageJobStore | None = None):
        self.config = config
        self.store = store

    def process_video(self, url: str, job_id: int | None = None, language: str = "") -> dict[str, Any]:
        import asyncio

        async def async_process() -> dict[str, Any]:
            num_clips = self.config.max_clips_per_video
            upload = self.config.auto_upload

            def progress_cb(status: str, message: str, pct: int) -> None:
                if not (self.store and job_id):
                    return
                try:
                    self.store.update_job(job_id, status, message, progress=pct)
                except Exception:
                    # Don't crash the pipeline due to job-store failures
                    pass

            return await run_pipeline(
                url,
                num_clips,
                upload,
                progress_cb,
                download_dir=self.config.download_dir,
                clips_dir=self.config.output_dir,
                clip_duration_range=self.config.clip_duration_range,
                config=self.config,
                language=language or self.config.caption_language,
            )

        # Use a fresh event loop to avoid nested loop issues in threads
        loop = asyncio.new_event_loop()
        try:
            return loop.run_until_complete(async_process())
        finally:
            loop.close()
