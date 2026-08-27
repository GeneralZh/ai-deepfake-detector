#!/usr/bin/env python3
"""Batch-detect a mixed list of files and URLs.

Usage:
    python examples/batch_detect.py \\
        --url https://example.com/a.jpg \\
        --url https://example.com/b.mp4 \\
        --file /local/path/c.png \\
        --mock

Concurrency defaults to 4 (set via ``DETECTOR_CONCURRENCY`` env var).
"""
from __future__ import annotations
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from ai_deepfake_detector import detect_batch  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="Batch-detect files and URLs.")
    parser.add_argument("--url", action="append", default=[],
                        help="Add a URL to the batch (can repeat).")
    parser.add_argument("--file", action="append", default=[],
                        help="Add a local file to the batch (can repeat).")
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--mock", action="store_true",
                        help="Use local mock backend.")
    args = parser.parse_args()

    if not args.url and not args.file:
        parser.error("Provide at least one --url or --file")

    items = []
    for u in args.url:
        items.append({"url": u})
    for f in args.file:
        items.append({"file": f})

    api_base = "http://127.0.0.1:8768" if args.mock else None
    api_key = "mock-key" if args.mock else None

    results = detect_batch(
        items,
        concurrency=args.concurrency,
        api_base=api_base,
        api_key=api_key,
    )

    print("=" * 70)
    print("  批量检测结果 ({n} 项)".format(n=len(results)))
    print("=" * 70)
    for item, r in zip(items, results):
        target = item.get("url") or item.get("file")
        print()
        print("目标: {t}".format(t=target))
        print("判定: {v}  (confidence={c:.1f}%)".format(
            v=r.verdict, c=r.confidence,
        ))
        if r.verdict == "error":
            print("原因: {r}".format(r=r.reason))
    print()


if __name__ == "__main__":
    main()
