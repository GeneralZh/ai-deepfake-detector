"""ai-deepfake-detector: Detect AI-generated / deepfake images and videos.

Run as a module:
    python -m ai_deepfake_detector <target> [--mock]
"""
from __future__ import annotations

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
