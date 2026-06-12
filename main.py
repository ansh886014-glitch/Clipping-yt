from __future__ import annotations

import argparse
import logging

from shorts_clipper.config import load_config
from shorts_clipper.pipeline import ShortsClipperPipeline


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate YouTube Shorts clips from a source video.")
    parser.add_argument("--url", required=True, help="YouTube video or Shorts URL")
    parser.add_argument("--config", default="config.json", help="Path to config JSON")
    return parser.parse_args()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    args = parse_args()
    config = load_config(args.config)
    pipeline = ShortsClipperPipeline(config)
    result = pipeline.process_video(args.url)

    print(f"Generated {len(result['clips'])} clip records")
    for index, clip in enumerate(result["clips"], 1):
        print(f"{index}. {clip.get('clip_path', 'failed')}")
        if clip.get("youtube_url"):
            print(f"   Uploaded: {clip['youtube_url']}")


if __name__ == "__main__":
    main()
