"""Mock backend for offline development.

Implements the Meiya PICO AI Detection V2 protocol with deterministic responses:

  - URL hash buckets to fake / real / uncertain (uncertain = invalid label "2")
  - URL keyword triggers: auth-fail / rate-limit / boom / bad-json

Run as:
  $ python -m ai_deepfake_detector.mock_server
  # or
  $ ai-deepfake-mock

Then point your ``.env`` at ``http://127.0.0.1:8768``.
"""
from __future__ import annotations
import argparse
import hashlib
import logging
import time
import uuid

try:
    from fastapi import FastAPI, File, Form, Request, UploadFile
    from fastapi.responses import JSONResponse, PlainTextResponse
except ImportError as e:
    raise ImportError(
        "fastapi not installed. run: pip install fastapi uvicorn"
    ) from e

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [MOCK-DEEPFAKE] %(levelname)s | %(message)s",
)
log = logging.getLogger("mock-deepfake")

app = FastAPI(title="Mock Deepfake Detector", version="mock-Meiya PICO AI Detection V2")


def _bucket(file_url):
    # type: (str) -> str
    h = int(hashlib.md5(file_url.encode("utf-8")).hexdigest(), 16)
    bucket = h % 10
    if bucket <= 4:
        return "fake"
    if bucket <= 7:
        return "real"
    return "uncertain"


def _bucket_to_payload(file_url):
    # type: (str) -> dict
    b = _bucket(file_url)
    if b == "fake":
        return {
            "key": str(uuid.uuid4()),
            "fakeProperty": 85.0 + (hash(file_url) % 10),  # 85-94
            "label": "1",
            "faceNum": 1,
            "faceInfoList": [
                {"FaceRect": [120, 80, 200, 220], "FakeProperty": 88.0, "Label": "1"}
            ],
            "heatMapBase64": "",
        }
    if b == "real":
        return {
            "key": str(uuid.uuid4()),
            "fakeProperty": 10.0 + (hash(file_url) % 15),  # 10-24
            "label": "0",
            "faceNum": 1,
            "faceInfoList": [
                {"FaceRect": [120, 80, 200, 220], "FakeProperty": 15.0, "Label": "0"}
            ],
            "heatMapBase64": "",
        }
    return {
        "key": str(uuid.uuid4()),
        "fakeProperty": 45.0 + (hash(file_url) % 10),  # 45-54
        "label": "2",  # invalid label → client verdict = uncertain
        "faceNum": 0,
        "faceInfoList": [],
        "heatMapBase64": "",
    }


def _check_errors(file_url):
    """Return an error response for keyword-triggered failure paths, else None."""
    if "auth-fail" in file_url:
        return JSONResponse(
            status_code=401,
            content={"status": 401, "message": "API Key 无效", "data": None},
        )
    if "rate-limit" in file_url:
        return JSONResponse(
            status_code=429,
            content={"status": 429, "message": "请求频率过高，每分钟最多允许60次请求", "data": None},
        )
    if "boom" in file_url:
        return JSONResponse(
            status_code=500,
            content={"status": 500, "message": "Internal Server Error", "data": None},
        )
    if "bad-json" in file_url:
        return PlainTextResponse("not-json-at-all", status_code=200)
    return None


@app.get("/health")
async def health():
    return {"status": "ok", "service": "mock-deepfake-detector", "version": "Meiya PICO AI Detection V2-mock"}


@app.post("/ai/deepfakeApi")
async def detect_file_endpoint(
    multipartFile: UploadFile = File(...),
    dataType: str = Form(...),
    endUserId: str = Form(default="default"),
):
    """Multipart file upload mock."""
    log.info(
        "file upload  filename=%s  dataType=%s  endUserId=%s",
        multipartFile.filename, dataType, endUserId,
    )
    proxy_url = multipartFile.filename or "unknown"
    err = _check_errors(proxy_url)
    if err:
        return err

    data = _bucket_to_payload(proxy_url)
    return {
        "status": 200,
        "message": "success",
        "data": data,
        "timestamp": int(time.time() * 1000),
    }


@app.post("/ai/deepfakeApi/urlDetect")
async def detect_url_endpoint(request: Request):
    """URL detection mock."""
    body = await request.json()
    file_url = body.get("fileUrl", "")
    log.info(
        "urlDetect  fileUrl=%s  dataType=%s  endUserId=%s",
        file_url, body.get("dataType"), body.get("endUserId"),
    )

    err = _check_errors(file_url)
    if err:
        return err

    data = _bucket_to_payload(file_url)
    return {
        "status": 200,
        "message": "success",
        "data": data,
        "timestamp": int(time.time() * 1000),
    }


def main():
    """Start the mock server on 127.0.0.1:8768."""
    import uvicorn
    parser = argparse.ArgumentParser(description="Mock Meiya PICO AI Detection V2 backend")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8768)
    args = parser.parse_args()
    uvicorn.run("ai_deepfake_detector.mock_server:app", host=args.host,
                port=args.port, log_level="info")


if __name__ == "__main__":
    main()
