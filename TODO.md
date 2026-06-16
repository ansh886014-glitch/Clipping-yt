# TODO - Production readiness (AI Shorts Clipper)

## Milestone 1: Job store/status unification (API + pipeline)
- [x] Inspect `shorts_clipper/storage.py` schema and expected status values.
- [x] Update `shorts_clipper/pipeline.py` to use SQLite store types (string statuses) and remove `JobStatus` enum dependency.
- [x] Update `api_app.py` to align WebSocket final status values with pipeline/store.


## Milestone 2: Remove asyncio.run crash risk
- [ ] Refactor `ShortsClipperPipeline` to expose async processing internally and a safe sync wrapper.
- [ ] Ensure API thread runner calls the async method correctly.

## Milestone 3: Production hardening basics
- [ ] Add structured error_type/message storage + consistent failed status updates.
- [ ] Add startup dependency checks (ffmpeg/ffprobe).
- [ ] Add job-scoped artifact directories + cleanup on failure.

## Milestone 4: Quality gates
- [ ] Add minimal unit tests for URL validation and caption drawtext escaping.
- [ ] Add ruff/black configs (optional) and run lint.

