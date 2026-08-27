#!/usr/bin/env python3
"""Detect a single video file (URL or local path).

Usage:
    python examples/detect_video.py https://example.com/clip.mp4
    python examples/detect_video.py /local/path/clip.mp4 --mock
"""
from __future__ import annotations
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from ai_deepfake_detector import detect_url, detect_file  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="Detect a single video.")
    parser.add_argument("target", help="Local path or public URL.")
    parser.add_argument("--url", action="store_true",
                        help="Treat target as URL (otherwise inferred from extension).")
    parser.add_argument("--mock", action="store_true",
                        help="Use local mock backend.")
    args = parser.parse_args()

    api_base = "http://127.0.0.1:8768" if args.mock else None
    api_key = "mock-key" if args.mock else None

    if args.url or args.target.startswith(("http://", "https://")):
        result = detect_url(args.target, api_base=api_base, api_key=api_key)
    else:
        result = detect_file(args.target, api_base=api_base, api_key=api_key)

    print(result.humanize("en" if args.mock else "zh"))
    print()
    print(result.to_json())


if __name__ == "__main__":
    main()
