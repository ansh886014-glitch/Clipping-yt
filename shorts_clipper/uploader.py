from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

# NOTE: YouTube upload deps are intentionally imported lazily so the API can
# start in prototype mode without YouTube/google libraries installed.

from .config import settings


SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def _credentials():
    # Lazy imports (avoid ModuleNotFoundError during API startup)
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

    secrets_path = Path(settings.youtube_client_secrets_path)
    if not secrets_path.exists():
        raise FileNotFoundError(
            f"Missing YouTube OAuth client secrets file: {settings.youtube_client_secrets_path}"
        )

    token_path = Path("token.json")
    creds = None  # Credentials | None
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())

    if not creds or not creds.valid:
        flow = InstalledAppFlow.from_client_secrets_file(str(secrets_path), SCOPES)
        creds = flow.run_local_server(port=0)
        token_path.write_text(creds.to_json(), encoding="utf-8")

    return creds


def _upload(
    clip_path: str,
    title: str,
    description: str,
    tags: list[str],
    thumbnail_path: str | None,
) -> dict[str, str]:
    # Lazy imports (avoid ModuleNotFoundError during API startup)
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload

    youtube = build("youtube", "v3", credentials=_credentials())
    safe_title = title[:90]
    description = f"{description.rstrip()}\n\n#Shorts"
    category_id = getattr(settings, "youtube_category_id", "22") or "22"
    made_for_kids = bool(getattr(settings, "made_for_kids", False))

    body = {
        "snippet": {
            "title": safe_title,
            "description": description[:5000],
            "tags": tags,
            "categoryId": str(category_id)[:30],
        },
        "status": {
            "privacyStatus": settings.privacy_status,
            "selfDeclaredMadeForKids": made_for_kids,
        },
    }
    try:
        media = MediaFileUpload(clip_path, chunksize=-1, resumable=True, mimetype="video/mp4")
        response = youtube.videos().insert(part="snippet,status", body=body, media_body=media).execute()
        youtube_id = response["id"]
        if thumbnail_path and Path(thumbnail_path).exists():
            thumb = MediaFileUpload(thumbnail_path, mimetype="image/jpeg")
            youtube.thumbnails().set(videoId=youtube_id, media_body=thumb).execute()
        return {
            "youtube_id": youtube_id,
            "youtube_url": f"https://youtube.com/shorts/{youtube_id}",
            "status": "uploaded",
        }
    except HttpError as exc:
        try:
            payload: Any = json.loads(exc.content.decode("utf-8"))
            message = payload.get("error", {}).get("message", str(exc))
        except Exception:
            message = str(exc)
        raise RuntimeError(f"YouTube upload failed: {message}") from exc


async def upload_to_youtube(
    clip_path: str,
    title: str,
    description: str,
    tags: list[str],
    thumbnail_path: str | None = None,
) -> dict[str, str]:
    return await asyncio.to_thread(_upload, clip_path, title, description, tags, thumbnail_path)
