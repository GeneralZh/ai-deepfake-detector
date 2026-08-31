"""Command-line entry point.

Usage:
    $ ai-deepfake-detect <FILE_OR_URL> [--url] [--mock] [--json-only]
    $ python -m ai_deepfake_detector <FILE_OR_URL> [...]
"""
from __future__ import annotations
import argparse
import json
import logging
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(
        prog="ai-deepfake-detect",
        description="AI 深伪检测 CLI（基于 Meiya PICO AI Detection V2 协议）",
    )
    parser.add_argument("target", help="本地文件路径 或 公网 URL")
    parser.add_argument(
        "--url", action="store_true",
        help="把 target 当作 URL（默认按扩展名推断）",
    )
    parser.add_argument(
        "--type", choices=["image", "video"],
        help="强制指定数据类型（默认按扩展名推断）",
    )
    parser.add_argument(
        "--user-id", default="cli",
        help="endUserId（终端用户标识）",
    )
    parser.add_argument(
        "--mock", action="store_true",
        help="用本地 mock 后端 127.0.0.1:8768",
    )
    parser.add_argument(
        "--mock-base",
        help="自定义 mock 后端地址（覆盖默认）",
    )
    parser.add_argument(
        "--api-base", help="自定义鉴真 API base URL",
    )
    parser.add_argument(
        "--api-key", help="自定义鉴真 API Key",
    )
    parser.add_argument(
        "--language", choices=["zh", "en"], default="zh",
        help="humanize() 输出语言（默认 zh）",
    )
    parser.add_argument(
        "--json-only", action="store_true",
        help="只输出 JSON，不要人话",
    )
    parser.add_argument(
        "--quiet", action="store_true",
        help="不输出 INFO 级别日志",
    )

    args = parser.parse_args()
    if args.quiet:
        logging.getLogger("ai-deepfake-detector").setLevel(logging.WARNING)

    # Decide which backend to use
    api_base = args.api_base
    api_key = args.api_key
    if args.mock:
        api_base = api_base or "http://127.0.0.1:8768"
        api_key = api_key or "mock-key"  # mock 不校验
        print("[INFO] 使用本地 mock 后端: {b}".format(b=api_base), file=sys.stderr)
    elif args.mock_base:
        api_base = args.mock_base
        api_key = api_key or "mock-key"

    # Lazy import（避免没装 httpx 时 CLI 都起不来）
    from .client import detect_file, detect_url, infer_data_type
    from .result import DetectorResult

    # Infer type
    data_type = args.type
    if data_type is None and not args.url:
        try:
            data_type = infer_data_type(args.target)
        except ValueError:
            data_type = "image"  # 兜底

    # Execute
    if args.url:
        result = detect_url(
            args.target, data_type=data_type, end_user_id=args.user_id,
            api_base=api_base, api_key=api_key,
        )
    else:
        result = detect_file(
            args.target, data_type=data_type, end_user_id=args.user_id,
            api_base=api_base, api_key=api_key,
        )

    if args.json_only:
        print(result.to_json())
    else:
        print("=" * 60)
        print("目标: {t}".format(t=args.target))
        print("类型: {dt}".format(dt=data_type or "auto"))
        print("=" * 60)
        print(result.humanize(language=args.language))
        print()
        print(result.to_json())

    return 0 if result.verdict != "error" else 1


if __name__ == "__main__":
    sys.exit(main())
