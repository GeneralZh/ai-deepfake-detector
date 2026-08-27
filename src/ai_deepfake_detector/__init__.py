"""ai-deepfake-detector: Detect AI-generated / deepfake images and videos.

Based on the v260829 protocol from 国投智能 (Guotou Intelligent).
Supports file upload, URL detection, batch processing, and a mock
backend for offline development.
"""
from __future__ import annotations

__version__ = "0.1.0"
__all__ = [
    "DetectorClient",
    "DetectorResult",
    "FaceInfo",
    "detect_file",
    "detect_url",
    "detect_batch",
    "DataType",
    "Verdict",
]

# Python 3.7 兼容：Literal / PEP 604 / PEP 585
import sys as _sys
import typing as _typing

Literal = getattr(_typing, "Literal", None)
if Literal is None:
    try:
        from typing_extensions import Literal as _Literal
        Literal = _Literal
    except ImportError:
        Literal = None  # 3.7 fallback

if _sys.version_info >= (3, 9):
    list = list
    dict = dict
else:
    from typing import List as list, Dict as dict  # noqa: A001


# Type aliases (3.7 强校验失败时降级为 str)
if Literal is not None:
    DataType = Literal["image", "video"]
    Verdict = Literal["real", "fake", "uncertain", "error"]
else:
    DataType = str
    Verdict = str


# Lazy imports (避免在没装 fastapi 时 import mock_server 也失败)
def __getattr__(name):
    if name == "DetectorClient":
        from .client import DetectorClient
        return DetectorClient
    if name in ("detect_file", "detect_url", "detect_batch"):
        from .client import detect_file, detect_url, detect_batch
        return locals()[name]
    if name == "DetectorResult":
        from .result import DetectorResult
        return DetectorResult
    if name == "FaceInfo":
        from .result import FaceInfo
        return FaceInfo
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
