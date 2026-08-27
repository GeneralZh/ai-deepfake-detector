# API 参考

## 快速开始

```python
from ai_deepfake_detector import detect_file, detect_url, detect_batch

# 1. 文件检测
result = detect_file("/path/to/photo.jpg")
print(result.verdict)       # "fake" / "real" / "uncertain" / "error"
print(result.confidence)    # 0-100
print(result.humanize())     # 中文人话

# 2. URL 检测
result = detect_url("https://example.com/photo.jpg")

# 3. 批量检测
results = detect_batch([
    {"url": "https://example.com/a.jpg"},
    {"file": "/local/b.mp4", "endUserId": "user_123"},
])
```

---

## 同步 API

### `detect_file(file_path, ...)`

检测一个本地文件。

**参数**：
- `file_path` (`str` | `Path`)：本地文件路径
- `data_type` (`str`, 可选)：`"image"` 或 `"video"`；默认按扩展名推断
- `end_user_id` (`str`, 默认 `"default"`)：终端用户标识
- `api_base` (`str`, 可选)：自定义鉴真 API base URL
- `api_key` (`str`, 可选)：自定义 API Key

**返回**：`DetectorResult`

---

### `detect_url(file_url, ...)`

检测一个公网 URL。

**参数**：
- `file_url` (`str`)：`http://` 或 `https://` 开头的 URL
- `data_type` (`str`, 可选)：默认按扩展名推断
- `end_user_id` (`str`, 默认 `"default"`)
- `api_base`, `api_key`：同上

**返回**：`DetectorResult`

---

### `detect_batch(items, concurrency=4)`

并发批量检测文件 / URL 混合列表。

**参数**：
- `items` (`list[dict]`)：每个 dict 含：
  - `{"url": "...", "dataType": "image"}` 或
  - `{"file": "...", "dataType": "video", "endUserId": "..."}`
- `concurrency` (`int`, 默认 4)：并发数
- `api_base`, `api_key`：同上

**返回**：`list[DetectorResult]`，与输入顺序一一对应

---

## 异步 API

### `DetectorClient`

`async with` / 手动生命周期都支持。

```python
import asyncio
from ai_deepfake_detector import DetectorClient

async def main():
    client = DetectorClient()
    try:
        result = await client.detect_file("photo.jpg")
        print(result.verdict)
    finally:
        await client.close()

asyncio.run(main())
```

**构造函数**：`DetectorClient(api_base=None, api_key=None, timeout=None)`
- 默认从环境变量 `DETECTOR_API_BASE` / `DETECTOR_API_KEY` / `DETECTOR_TIMEOUT` 读
- 也可手动覆盖

**方法**：
- `async detect_file(file_path, data_type=None, end_user_id="default")`
- `async detect_url(file_url, data_type=None, end_user_id="default")`
- `async close()`

---

## 数据结构

### `DetectorResult`

| 字段              | 类型            | 说明                                       |
|-------------------|-----------------|--------------------------------------------|
| `verdict`         | str             | `"fake"` / `"real"` / `"uncertain"` / `"error"` |
| `confidence`      | float           | 0-100                                      |
| `evidence`        | str             | 简短技术依据（如"检测到 1 张人脸，其中 1 张疑似伪造"） |
| `model`           | str             | 后端模型版本（默认 `"v260829"`）            |
| `reason`          | str             | 仅当 `verdict == "error"` 时有值            |
| `key`             | str             | 后端 UUID                                  |
| `label`           | str             | 原始协议 label（`"0"`/`"1"`）               |
| `face_num`        | int \| None     | 人脸数（图片才有，视频为 None）             |
| `face_info_list`  | list[FaceInfo]  | 人脸详情（图片才有）                       |
| `heat_map_base64` | str             | 热力图 base64（图片 PS 模型才有）          |
| `raw`             | dict            | 原始协议响应（调试用）                     |

**方法**：
- `to_dict()` → `dict`
- `to_json()` → `str`（带缩进的 JSON）
- `humanize(language="zh")` → `str`（中文 / 英文 人话版）

### `FaceInfo`

| 字段            | 类型         | 说明                                       |
|-----------------|--------------|--------------------------------------------|
| `face_rect`     | list[int]    | `[x, y, width, height]`                   |
| `fake_property` | float        | 该人脸的伪造置信度                         |
| `label`         | str          | `"0"`（真实）/ `"1"`（伪造）              |

---

## 环境变量

| 变量                       | 默认值                                | 说明                          |
|----------------------------|----------------------------------------|-------------------------------|
| `DETECTOR_API_BASE`        | `https://aigc.ai300188.cn:9009`        | 鉴真后端 base URL              |
| `DETECTOR_API_KEY`         | (必填)                                 | 鉴真 API Key（≥32 字符）       |
| `DETECTOR_TIMEOUT`         | `60`（秒）                             | HTTP 请求超时                  |
| `DETECTOR_THRESHOLD_FAKE`  | `70.0`                                 | fake 判定阈值（label=1 且 fp ≥ 此值 → fake） |
| `DETECTOR_THRESHOLD_REAL`  | `30.0`                                 | real 判定阈值（label=0 且 fp ≤ 此值 → real） |
| `LOG_LEVEL`                | `INFO`                                 | Python logging 级别            |

---

## 错误码对照

| 来源             | 类型   | 含义                                       |
|------------------|--------|--------------------------------------------|
| HTTP 401         | 鉴权   | API Key 无效或缺失                         |
| HTTP 429         | 限流   | 每分钟 60 次 / 每天 1000 次                |
| HTTP 5xx         | 服务   | 后端异常                                   |
| 业务 400         | URL    | URL 协议不对 / SSRF / 下载失败 / 超 500MB  |
| JSON 解析失败    | 格式   | 响应不是合法 JSON                          |
| 文件不存在       | 输入   | 本地路径不存在                             |
| 扩展名不支持     | 输入   | 不是 jpg/jpeg/png/bmp/webp/mp4/avi/mov/mkv |

所有错误情况下 `DetectorResult.verdict == "error"`，原因见 `reason` 字段。
