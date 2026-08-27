"""DetectorClient: HTTP client for the v260829 protocol.

Implements two endpoints per the spec:
  - POST /ai/deepfakeApi          multipart/form-data (file upload)
  - POST /ai/deepfakeApi/urlDetect application/json (URL detect)

Both endpoints require an ``X-Deepfake-Api-Key`` header.
"""
from __future__ import annotations
import asyncio
import base64
import logging
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

import httpx

from .result import DetectorResult, FaceInfo

logger = logging.getLogger("ai-deepfake-detector")
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


# ────────────────────────────────────────────────────────────────────
# Configuration (env vars > defaults)
# ────────────────────────────────────────────────────────────────────

DETECTOR_API_BASE = os.getenv("DETECTOR_API_BASE", "https://aigc.ai300188.cn:9009").rstrip("/")
DETECTOR_API_KEY = os.getenv("DETECTOR_API_KEY", "")
DETECTOR_TIMEOUT = float(os.getenv("DETECTOR_TIMEOUT", "60"))
DETECTOR_THRESHOLD_FAKE = float(os.getenv("DETECTOR_THRESHOLD_FAKE", "70"))
DETECTOR_THRESHOLD_REAL = float(os.getenv("DETECTOR_THRESHOLD_REAL", "30"))

IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".bmp", ".webp")
VIDEO_EXTS = (".mp4", ".avi", ".mov", ".mkv")
MAX_FILE_SIZE_MB = 500


# ────────────────────────────────────────────────────────────────────
# Helpers
# ────────────────────────────────────────────────────────────────────

def infer_data_type(path_or_url):
    # type: (str) -> str
    """Infer ``"image"`` or ``"video"`` from a file path or URL.

    Raises ``ValueError`` if the extension is not recognised.
    """
    # Strip fragment first, then query string
    p = path_or_url.lower().split("#")[0].split("?")[0]
    if any(p.endswith(ext) for ext in IMAGE_EXTS):
        return "image"
    if any(p.endswith(ext) for ext in VIDEO_EXTS):
        return "video"
    raise ValueError(
        "无法推断 dataType: {p}\n图片支持: {i}\n视频支持: {v}".format(
            p=path_or_url, i=IMAGE_EXTS, v=VIDEO_EXTS
        )
    )


def _data_type_str(dt):
    # type: (str) -> str
    """multipart 端点要 string（PDF 协议要求）"""
    return "0" if dt == "image" else "1"


def _data_type_int(dt):
    # type: (str) -> int
    """urlDetect 端点要 int（PDF 协议要求）"""
    return 0 if dt == "image" else 1


def _label_to_verdict(label, fake_property, threshold_fake=None, threshold_real=None):
    # type: (str, float, float, float) -> str
    if str(label) == "1" and fake_property >= (threshold_fake or DETECTOR_THRESHOLD_FAKE):
        return "fake"
    if str(label) == "0" and fake_property <= (threshold_real or DETECTOR_THRESHOLD_REAL):
        return "real"
    return "uncertain"


def _build_evidence(face_num, face_info_list, heat_map):
    # type: (int, list, str) -> str
    parts = []
    if face_num:
        parts.append("检测到 {n} 张人脸".format(n=face_num))
    if face_info_list:
        fake_faces = sum(1 for f in face_info_list if f.label == "1")
        parts.append("其中 {n} 张疑似伪造".format(n=fake_faces))
    if heat_map:
        parts.append("附热力图")
    if not parts:
        parts.append("fakeProperty 数值触发判定")
    return " | ".join(parts)


# ────────────────────────────────────────────────────────────────────
# Response parsing
# ────────────────────────────────────────────────────────────────────

def parse_response(data, threshold_fake=None, threshold_real=None):
    # type: (dict, float, float) -> DetectorResult
    """Parse the raw v260829 protocol response.

    Handles:
      - HTTP business error (``status != 200``)
      - Missing ``data`` field
      - Empty ``faceInfoList`` (video case)
      - Both ``label=0`` and ``label=1`` outcomes
    """
    biz_status = data.get("status")
    if biz_status != 200:
        msg = data.get("message", "未知错误")
        return DetectorResult(
            verdict="error",
            confidence=0,
            reason="鉴真业务错误 {s}: {m}".format(s=biz_status, m=msg),
            raw=data,
        )

    result = data.get("data") or {}
    fake_property = float(result.get("fakeProperty") or 0)
    label = str(result.get("label", ""))

    face_info_list = []
    for fi in (result.get("faceInfoList") or []):
        try:
            face_info_list.append(FaceInfo(
                face_rect=list(fi.get("FaceRect") or []),
                fake_property=float(fi.get("FakeProperty") or 0),
                label=str(fi.get("Label", "")),
            ))
        except Exception as e:
            # Skip malformed entries (do NOT add a FaceInfo with empty defaults)
            logger.debug("Skipping malformed faceInfoList entry: %s (err=%s)", fi, e)

    face_num = result.get("faceNum")
    heat_map = result.get("heatMapBase64", "")

    return DetectorResult(
        verdict=_label_to_verdict(label, fake_property, threshold_fake, threshold_real),
        confidence=fake_property,
        evidence=_build_evidence(face_num, face_info_list, heat_map),
        key=result.get("key", ""),
        label=label,
        face_num=face_num if isinstance(face_num, int) else None,
        face_info_list=face_info_list,
        heat_map_base64=heat_map,
        raw=data,
    )


# ────────────────────────────────────────────────────────────────────
# HTTP client
# ────────────────────────────────────────────────────────────────────

class DetectorClient:
    """Async HTTP client for the v260829 protocol.

    Example:
        >>> import asyncio
        >>> from ai_deepfake_detector import DetectorClient
        >>> async def main():
        ...     client = DetectorClient()
        ...     result = await client.detect_file("photo.jpg")
        ...     print(result.humanize())
        ...     await client.close()
        >>> asyncio.run(main())
    """

    ENDPOINT_UPLOAD = "/ai/deepfakeApi"
    ENDPOINT_URL = "/ai/deepfakeApi/urlDetect"

    def __init__(self, api_base=None, api_key=None, timeout=None):
        # type: (str, str, float) -> None
        self.api_base = (api_base or DETECTOR_API_BASE).rstrip("/")
        self.api_key = api_key or DETECTOR_API_KEY
        self.timeout = timeout or DETECTOR_TIMEOUT
        if not self.api_key or self.api_key == "your_32_char_api_key_here_replace_me":
            logger.warning("DETECTOR_API_KEY 未配置或为占位符")
        self._client = httpx.AsyncClient(timeout=self.timeout)

    async def close(self):
        await self._client.aclose()

    # ─── File upload (multipart) ───
    async def detect_file(
        self,
        file_path,
        data_type=None,
        end_user_id="default",
        api_base=None,
        api_key=None,
    ):
        # type: (str, str, str, str, str) -> DetectorResult
        base = (api_base or self.api_base).rstrip("/")
        key = api_key or self.api_key
        file_path = Path(file_path)

        if not file_path.exists():
            return DetectorResult(verdict="error", confidence=0,
                                  reason="文件不存在: {p}".format(p=file_path))

        size_mb = file_path.stat().st_size / (1024 * 1024)
        if size_mb > MAX_FILE_SIZE_MB:
            return DetectorResult(
                verdict="error", confidence=0,
                reason="文件 {s:.1f}MB 超过 {m}MB 限制".format(
                    s=size_mb, m=MAX_FILE_SIZE_MB
                ),
            )

        if data_type is None:
            try:
                data_type = infer_data_type(str(file_path))
            except ValueError as e:
                return DetectorResult(verdict="error", confidence=0, reason=str(e))

        url = "{b}{ep}".format(b=base, ep=self.ENDPOINT_UPLOAD)
        headers = {"X-Deepfake-Api-Key": key}

        try:
            with open(file_path, "rb") as f:
                files = {"multipartFile": (file_path.name, f, "application/octet-stream")}
                data = {
                    "dataType": _data_type_str(data_type),
                    "endUserId": end_user_id,
                }
                logger.info("POST %s file=%s dataType=%s",
                            url, file_path.name, data["dataType"])
                if base != self.api_base or key != self.api_key:
                    # ad-hoc override: use a one-shot client
                    async with httpx.AsyncClient(timeout=self.timeout) as c:
                        r = await c.post(url, files=files, data=data, headers=headers)
                else:
                    r = await self._client.post(url, files=files, data=data, headers=headers)
        except httpx.HTTPError as e:
            return DetectorResult(verdict="error", confidence=0, reason="网络异常: {e}".format(e=e))

        return _handle_http_response(r)

    # ─── URL detection (json) ───
    async def detect_url(
        self,
        file_url,
        data_type=None,
        end_user_id="default",
        api_base=None,
        api_key=None,
    ):
        # type: (str, str, str, str, str) -> DetectorResult
        base = (api_base or self.api_base).rstrip("/")
        key = api_key or self.api_key

        if not file_url.startswith(("http://", "https://")):
            return DetectorResult(verdict="error", confidence=0,
                                  reason="URL 必须以 http:// 或 https:// 开头")

        if data_type is None:
            try:
                data_type = infer_data_type(file_url)
            except ValueError as e:
                return DetectorResult(verdict="error", confidence=0, reason=str(e))

        url = "{b}{ep}".format(b=base, ep=self.ENDPOINT_URL)
        body = {
            "fileUrl": file_url,
            "dataType": _data_type_int(data_type),
            "endUserId": end_user_id,
        }
        headers = {
            "Content-Type": "application/json",
            "X-Deepfake-Api-Key": key,
        }

        try:
            logger.info("POST %s fileUrl=%s...", url, file_url[:80])
            if base != self.api_base or key != self.api_key:
                async with httpx.AsyncClient(timeout=self.timeout) as c:
                    r = await c.post(url, json=body, headers=headers)
            else:
                r = await self._client.post(url, json=body, headers=headers)
        except httpx.HTTPError as e:
            return DetectorResult(verdict="error", confidence=0, reason="网络异常: {e}".format(e=e))

        return _handle_http_response(r)


def _handle_http_response(r):
    # type: (httpx.Response) -> DetectorResult
    """Unified HTTP status + business code handling."""
    if r.status_code == 401:
        return DetectorResult(verdict="error", confidence=0,
                              reason="鉴真 API Key 无效或缺失（401）")
    if r.status_code == 429:
        return DetectorResult(
            verdict="error", confidence=0,
            reason="鉴真 API 限流（429，每分钟 60 次/每天 1000 次）",
        )
    if r.status_code >= 500:
        return DetectorResult(verdict="error", confidence=0,
                              reason="鉴真服务异常 HTTP {s}".format(s=r.status_code))

    try:
        data = r.json()
    except Exception as e:
        return DetectorResult(
            verdict="error", confidence=0,
            reason="响应非 JSON: {e}（HTTP {s}）".format(e=e, s=r.status_code),
        )

    return parse_response(data)


# ────────────────────────────────────────────────────────────────────
# Synchronous convenience wrappers
# ────────────────────────────────────────────────────────────────────

def detect_file(file_path, **kwargs):
    # type: (str, dict) -> DetectorResult
    """Synchronous file detection (single-shot).

    For repeated calls, instantiate a :class:`DetectorClient` directly.
    """
    return asyncio.run(_async_detect_file(file_path, **kwargs))


def detect_url(file_url, **kwargs):
    # type: (str, dict) -> DetectorResult
    """Synchronous URL detection (single-shot)."""
    return asyncio.run(_async_detect_url(file_url, **kwargs))


def detect_batch(items, concurrency=4, api_base=None, api_key=None):
    # type: (list, int, str, str) -> list
    """Batch-detect a mixed list of files and URLs.

    ``items`` is a list of dicts; each dict has either
    ``{"file": "path.jpg", "dataType": "image", "endUserId": "..."}`` or
    ``{"url": "https://...", "dataType": "video", "endUserId": "..."}``.
    Returns a list of :class:`DetectorResult` in input order.
    """
    return asyncio.run(_async_detect_batch(items, concurrency, api_base, api_key))


async def _async_detect_file(file_path, **kwargs):
    client = DetectorClient()
    try:
        return await client.detect_file(file_path, **kwargs)
    finally:
        await client.close()


async def _async_detect_url(file_url, **kwargs):
    client = DetectorClient()
    try:
        return await client.detect_url(file_url, **kwargs)
    finally:
        await client.close()


async def _async_detect_batch(items, concurrency, api_base=None, api_key=None):
    sem = asyncio.Semaphore(concurrency)
    own_client = (api_base is not None) or (api_key is not None)
    client = DetectorClient(api_base=api_base, api_key=api_key) if own_client else DetectorClient()

    async def _one(item):
        async with sem:
            if "file" in item and item["file"]:
                return await client.detect_file(
                    file_path=item["file"],
                    data_type=item.get("dataType"),
                    end_user_id=item.get("endUserId", "default"),
                )
            if "url" in item and item["url"]:
                return await client.detect_url(
                    file_url=item["url"],
                    data_type=item.get("dataType"),
                    end_user_id=item.get("endUserId", "default"),
                )
            return DetectorResult(verdict="error", confidence=0,
                                  reason="item 需包含 file 或 url 字段")

    try:
        return await asyncio.gather(*[_one(i) for i in items])
    finally:
        if own_client:
            await client.close()
