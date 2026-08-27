# ai-deepfake-detector

> Detect AI-generated / deepfake images and videos via the **v260829** protocol.
>
> 基于 v260829 协议的图片/视频 AI 生成检测客户端。

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.7%20%7C%203.8%20%7C%203.9%20%7C%203.10%20%7C%203.11%20%7C%203.12-blue)](https://www.python.org/)
[![Tests](https://img.shields.io/badge/tests-13%20passing-brightgreen)](tests/)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

[English](#english) · [中文](#中文)

---

## English

### What is this?

A Python client for the **国投智能 (Guotou Intelligent) deepfake detection API** (protocol `v260829`).

- 📷 **Image detection**: detect AI-generated faces, GAN artefacts, photoshop tampering
- 🎬 **Video detection**: detect deepfake videos (face swap, expression manipulation, etc.)
- 🔌 **Two endpoints**: file upload (multipart) and URL submission (JSON)
- ⚡ **Sync + async APIs**: drop-in `detect_file("photo.jpg")` or full async `DetectorClient`
- 🧪 **13 integration tests** pass against the included mock backend
- 🐍 **Python 3.7–3.12** compatible

### Install

```bash
pip install ai-deepfake-detector
```

For the mock backend (development / CI):

```bash
pip install "ai-deepfake-detector[mock]"
```

### Quick start

```python
from ai_deepfake_detector import detect_file, detect_url

# 1. Local file
result = detect_file("/path/to/photo.jpg")
print(result.humanize(language="en"))
# ✓ Verdict: no AI-generation traces detected (confidence 12.0%)

# 2. Public URL
result = detect_url("https://example.com/clip.mp4")
print(result.verdict, result.confidence)
# 'fake' 88.0
```

### CLI

```bash
ai-deepfake-detect /path/to/photo.jpg
ai-deepfake-detect https://example.com/clip.mp4 --url
ai-deepfake-detect photo.jpg --mock --json-only
```

### Configuration

```bash
# .env
DETECTOR_API_BASE=https://aigc.ai300188.cn:9009
DETECTOR_API_KEY=dfk_your_32_char_api_key_here
DETECTOR_TIMEOUT=60
DETECTOR_THRESHOLD_FAKE=70.0
DETECTOR_THRESHOLD_REAL=30.0
```

### Verdict logic

| Backend response                              | Normalized `verdict` |
|-----------------------------------------------|----------------------|
| `label="1"` AND `fakeProperty ≥ 70`          | `fake`               |
| `label="0"` AND `fakeProperty ≤ 30`          | `real`               |
| anything else                                 | `uncertain`          |

Adjust thresholds via `DETECTOR_THRESHOLD_FAKE` / `DETECTOR_THRESHOLD_REAL`.

### Documentation

- **[Protocol details](docs/protocol.md)** — full v260829 spec
- **[API reference](docs/api.md)** — sync + async API docs
- **[Response examples](docs/response_examples.md)** — all response shapes
- **[Contributing](CONTRIBUTING.md)** — dev setup, tests, PR process

### Protocol limits (per the spec)

- File size: **500 MB** max
- Rate limit: **60/min** and **1000/day** per API key
- Supported image formats: jpg, jpeg, png, bmp, webp
- Supported video formats: mp4, avi, mov, mkv

### License

MIT — see [LICENSE](LICENSE).

---

## 中文

### 这是什么？

国投智能鉴真 API（协议 v260829）的 Python 客户端。

- 📷 **图片检测**：识别 AI 生成人脸、GAN 伪影、PS 篡改
- 🎬 **视频检测**：识别深度伪造视频（换脸、表情操控等）
- 🔌 **两种调用方式**：文件上传（multipart）+ URL 提交（JSON）
- ⚡ **同步 + 异步 API**：一行 `detect_file("photo.jpg")` 或完整异步 `DetectorClient`
- 🧪 **13 个集成测试**对内置 mock 后端全部通过
- 🐍 **Python 3.7–3.12** 全版本兼容

### 安装

```bash
pip install ai-deepfake-detector
```

需要 mock 后端（开发 / CI 用）：

```bash
pip install "ai-deepfake-detector[mock]"
```

### 快速开始

```python
from ai_deepfake_detector import detect_file, detect_url

# 1. 本地文件
result = detect_file("/path/to/photo.jpg")
print(result.humanize())  # 默认中文
# ✓ 判定：未检出 AI 生成痕迹（置信度 12.0%）

# 2. 公网 URL
result = detect_url("https://example.com/clip.mp4")
print(result.verdict, result.confidence)
# 'fake' 88.0
```

### 命令行

```bash
ai-deepfake-detect /path/to/photo.jpg
ai-deepfake-detect https://example.com/clip.mp4 --url
ai-deepfake-detect photo.jpg --mock --json-only
```

### 配置

```bash
# .env
DETECTOR_API_BASE=https://aigc.ai300188.cn:9009
DETECTOR_API_KEY=dfk_你的32位以上API_Key
DETECTOR_TIMEOUT=60
DETECTOR_THRESHOLD_FAKE=70.0
DETECTOR_THRESHOLD_REAL=30.0
```

### 判定逻辑

| 后端响应                                     | 归一化 `verdict` |
|----------------------------------------------|------------------|
| `label="1"` 且 `fakeProperty ≥ 70`          | `fake`           |
| `label="0"` 且 `fakeProperty ≤ 30`          | `real`           |
| 其他                                        | `uncertain`      |

可通过 `DETECTOR_THRESHOLD_FAKE` / `DETECTOR_THRESHOLD_REAL` 调整。

### 文档

- **[协议详情](docs/protocol.md)** — v260829 完整规范
- **[API 参考](docs/api.md)** — 同步 + 异步 API
- **[响应样例](docs/response_examples.md)** — 所有响应格式
- **[贡献指南](CONTRIBUTING.md)** — 开发环境、测试、PR 流程

### 协议限制（按规范）

- 文件大小：**500 MB** 最大
- 限流：**每分钟 60 次** / **每天 1000 次**（按 API Key）
- 支持图片格式：jpg, jpeg, png, bmp, webp
- 支持视频格式：mp4, avi, mov, mkv

### 许可证

MIT — 见 [LICENSE](LICENSE)。

---

## Star History

If this project helped you, a ⭐ would be appreciated!

## Acknowledgments

- 协议依据：《深伪_接口文档_v260829.pdf》
- 项目维护：[email protected]
