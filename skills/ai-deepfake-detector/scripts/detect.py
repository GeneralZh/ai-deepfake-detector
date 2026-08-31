#!/usr/bin/env python3
"""Agent Skill standalone CLI: detect AI-generated / deepfake media.

Works in three environments without manual setup:
  1. Source repo checkout   -> imports <repo>/src/ai_deepfake_detector
  2. Package installed      -> imports ai_deepfake_detector normally
  3. Fresh machine          -> auto `pip install ai-deepfake-detector`

Exit codes: 0=real, 1=fake, 2=uncertain, 3=error.

Usage:
    python detect.py <FILE_OR_URL> [--type image|video] [--json] [--lang zh|en]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

EXIT_MAP = {"real": 0, "fake": 1, "uncertain": 2, "error": 3}


def _ensure_importable():
    # type: () -> None
    """Prefer repo src layout, then installed package, else pip install."""
    repo_src = Path(__file__).resolve().parents[3] / "src"
    if (repo_src / "ai_deepfake_detector" / "client.py").is_file():
        sys.path.insert(0, str(repo_src))
        return
    try:
        import ai_deepfake_detector  # noqa: F401
    except ImportError:
        print("[skill] installing ai-deepfake-detector from PyPI ...", file=sys.stderr)
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "--quiet", "ai-deepfake-detector",
        ])


def main():
    parser = argparse.ArgumentParser(description="AI 深伪检测（鉴真 Meiya PICO AI Detection V2 协议）")
    parser.add_argument("target", help="本地文件路径 或 公网 URL")
    parser.add_argument("--type", choices=["image", "video", "auto"], default="auto",
                        help="数据类型（默认按扩展名推断）")
    parser.add_argument("--json", action="store_true", help="输出完整 JSON")
    parser.add_argument("--lang", choices=["zh", "en"], default="zh", help="结论语言")
    parser.add_argument("--user-id", default="agent-skill", help="endUserId")
    args = parser.parse_args()

    _ensure_importable()
    from ai_deepfake_detector import detect_file, detect_url

    data_type = None if args.type == "auto" else args.type
    if args.target.startswith(("http://", "https://")):
        result = detect_url(args.target, data_type=data_type, end_user_id=args.user_id)
    else:
        if not Path(args.target).exists():
            print("文件不存在: {t}".format(t=args.target), file=sys.stderr)
            return EXIT_MAP["error"]
        result = detect_file(args.target, data_type=data_type, end_user_id=args.user_id)

    if args.json:
        print(result.to_json())
    else:
        print(result.humanize(language=args.lang))
        print("verdict={v} confidence={c} key={k}".format(
            v=result.verdict, c=result.confidence, k=result.key or "-"))
    return EXIT_MAP.get(result.verdict, EXIT_MAP["error"])


if __name__ == "__main__":
    raise SystemExit(main())
