from __future__ import annotations

import inspect
from pathlib import Path
from typing import Any, Callable

from .clip_renderer import render_clip
from .config import Config
from .downloader import download_video
from .job_store import JobStatus
from .storage import JobStore as StorageJobStore
from .transcriber import transcribe
from .uploader import upload_to_youtube
from .viral_detector import detect_viral_moments


ProgressCallback = Callable[[JobStatus, str, int], Any]


async def _progress(progress_cb: ProgressCallback, status: JobStatus, message: str, pct: int) -> None:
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
) -> dict[str, Any]:
    video_metadata: dict[str, Any] | None = None
    rendered_clips: list[dict[str, Any]] = []
    try:
        try:
            await _progress(progress_cb, JobStatus.DOWNLOADING, "Downloading source video", 2)
            video_metadata = await download_video(
                url,
                download_dir,
                lambda pct, msg: progress_cb(JobStatus.DOWNLOADING, msg, max(2, min(19, int(pct * 0.18) + 2))),
            )
            await _progress(progress_cb, JobStatus.DOWNLOADING, "Download complete", 20)
        except Exception as exc:
            raise RuntimeError(f"download step failed: {exc}") from exc

        try:
            await _progress(progress_cb, JobStatus.TRANSCRIBING, "Transcribing audio", 21)
            transcript = await transcribe(
                video_metadata["audio_path"],
                lambda pct, msg: progress_cb(JobStatus.TRANSCRIBING, msg, 20 + int(pct * 0.2)),
            )
            await _progress(progress_cb, JobStatus.TRANSCRIBING, "Transcription complete", 40)
        except Exception as exc:
            raise RuntimeError(f"transcription step failed: {exc}") from exc

        try:
            await _progress(progress_cb, JobStatus.DETECTING, "Detecting viral moments with Claude", 42)
            moments = await detect_viral_moments(transcript, video_metadata, num_clips)
            await _progress(progress_cb, JobStatus.DETECTING, "Viral detection complete", 50)
        except Exception as exc:
            raise RuntimeError(f"viral detection step failed: {exc}") from exc

        total = max(1, len(moments))
        for index, moment in enumerate(moments, 1):
            try:
                base = 50 + int(((index - 1) / total) * 40)
                await _progress(progress_cb, JobStatus.RENDERING, f"Rendering clip {index} of {total}", base)
                clip_render = await render_clip(
                    video_metadata["video_path"],
                    moment,
                    transcript,
                    clips_dir,
                    lambda pct, msg, i=index: progress_cb(
                        JobStatus.RENDERING,
                        f"{msg} {i} of {total}",
                        50 + int((((i - 1) + (pct / 100)) / total) * 40),
                    ),
                )
                clip = {
                    **clip_render,
                    "moment_data": {
                        "start_time": moment["start_seconds"],
                        "end_time": moment["end_seconds"],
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
                    JobStatus.RENDERING,
                    f"Rendered clip {index} of {total}",
                    50 + int((index / total) * 40),
                )
            except Exception as exc:
                raise RuntimeError(f"render step failed for clip {index}: {exc}") from exc

        if upload:
            for index, clip in enumerate(rendered_clips, 1):
                try:
                    pct = 90 + int(((index - 1) / max(1, len(rendered_clips))) * 10)
                    await _progress(progress_cb, JobStatus.UPLOADING, f"Uploading clip {index}", pct)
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

        await _progress(progress_cb, JobStatus.DONE, "Pipeline complete", 100)
        return {
            "original_video": {
                "title": video_metadata.get("title", "Untitled video"),
                "channel": video_metadata.get("channel", ""),
                "duration": int(video_metadata.get("duration") or 0),
                "thumbnail": video_metadata.get("thumbnail_url", ""),
                "webpage_url": video_metadata.get("webpage_url", url),
            },
            "clips": rendered_clips,
        }
    except Exception:
        if video_metadata:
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

    def process_video(self, url: str, job_id: int | None = None) -> dict[str, Any]:
        import asyncio
        
        async def async_process():
            num_clips = self.config.max_clips_per_video
            upload = self.config.auto_upload
            
            def progress_cb(status: JobStatus, message: str, pct: int):
                if self.store and job_id:
                    try:
                        public_status = "completed" if status == JobStatus.DONE else status.value
                        self.store.update_job(job_id, public_status, message, progress=pct)
                    except Exception:
                        pass
            
            return await run_pipeline(
                url,
                num_clips,
                upload,
                progress_cb,
                download_dir=self.config.download_dir,
                clips_dir=self.config.output_dir,
            )
        
        return asyncio.run(async_process())
