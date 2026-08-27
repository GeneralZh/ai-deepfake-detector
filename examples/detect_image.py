#!/usr/bin/env python3
"""Detect a single local image file.

Usage:
    python examples/detect_image.py /path/to/photo.jpg
    python examples/detect_image.py /path/to/photo.jpg --mock
"""
from __future__ import annotations
import argparse
import sys
from pathlib import Path

# Allow running as a script from the repo root
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from ai_deepfake_detector import detect_file  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="Detect a single image file.")
    parser.add_argument("path", help="Path to the image (jpg/jpeg/png/bmp/webp).")
    parser.add_argument("--mock", action="store_true",
                        help="Use local mock backend at 127.0.0.1:8768.")
    args = parser.parse_args()

    api_base = "http://127.0.0.1:8768" if args.mock else None
    api_key = "mock-key" if args.mock else None

    result = detect_file(args.path, api_base=api_base, api_key=api_key)
    print(result.humanize("zh" if not args.mock else "en"))
    print()
    print(result.to_json())


if __name__ == "__main__":
    main()
