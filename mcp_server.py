import asyncio
import logging
from typing import Any, List, Dict
# pyrefly: ignore [missing-import]
from mcp.server.fastmcp import FastMCP

from shorts_clipper.downloader import download_video, validate_youtube_url
from shorts_clipper.transcriber import transcribe_video
from shorts_clipper.viral_detector import ViralClipDetector
from shorts_clipper.config import load_config

# Initialize FastMCP Server
mcp = FastMCP("ClippingYT")
config = load_config()

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger("mcp_server")


@mcp.tool()
async def download_youtube(url: str, output_dir: str = "downloads") -> Dict[str, Any]:
    """
    Download a YouTube video.

    Args:
        url: The YouTube URL.
        output_dir: The directory to save the downloaded video.
    """
    if not validate_youtube_url(url):
        return {"error": "Invalid YouTube URL"}

    logger.info(f"Downloading video from {url} to {output_dir}...")
    
    # Progress callback can just log
    def progress_cb(pct: int, message: str):
        pass # In a real scenario we'd stream this

    try:
        result = await download_video(url, output_dir, progress_cb)
        return {"success": True, "data": result}
    except Exception as e:
        logger.error(f"Download failed: {str(e)}")
        return {"error": str(e)}


@mcp.tool()
async def transcribe(video_path: str, language: str = "") -> Dict[str, Any]:
    """
    Transcribe a downloaded video file to text segments.

    Args:
        video_path: Path to the downloaded video file.
        language: Optional language code (e.g., 'en', 'es').
    """
    logger.info(f"Transcribing {video_path}...")
    try:
        result = await transcribe(video_path, language=language)
        return {"success": True, "data": result}
    except Exception as e:
        logger.error(f"Transcription failed: {str(e)}")
        return {"error": str(e)}


@mcp.tool()
async def detect_viral(transcript_segments: List[Dict[str, Any]], duration: int, title: str = "", description: str = "") -> Dict[str, Any]:
    """
    Detect viral clip moments from a transcript.

    Args:
        transcript_segments: The output of the transcribe tool.
        duration: The total video duration in seconds.
        title: The video title.
        description: The video description.
    """
    logger.info(f"Detecting viral moments for {duration}s video...")
    detector = ViralClipDetector(config.openai_api_key)
    try:
        clips = detector.detect_clips(transcript_segments, duration, title, description)
        return {"success": True, "data": clips}
    except Exception as e:
        logger.error(f"Viral detection failed: {str(e)}")
        return {"error": str(e)}


if __name__ == "__main__":
    import os
    # Run the MCP server over SSE for Railway hosting
    port = int(os.environ.get("PORT", 8000))
    mcp.run(transport="sse", port=port)
