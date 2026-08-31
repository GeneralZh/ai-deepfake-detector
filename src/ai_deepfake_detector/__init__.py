"""ai-deepfake-detector: Detect AI-generated / deepfake images and videos.

Based on the Meiya PICO AI Detection V2 protocol.
Supports file upload, URL detection, batch processing, and a mock
backend for offline development.
"""
from __future__ import annotations

import sys as _sys
import typing as _typing

__version__ = "0.2.0"

__all__ = [
    "DetectorClient",
    "DetectorResult",
    "FaceInfo",
    "detect_file",
    "detect_url",
    "detect_batch",
    "DataType",
    "Verdict",
    "__version__",
]

# typing.Literal requires Python >= 3.8 (matches requires-python)
if _sys.version_info >= (3, 8):
    from typing import Literal as _Literal

    DataType = _Literal["image", "video"]
    Verdict = _Literal["real", "fake", "uncertain", "error"]
else:  # pragma: no cover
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
