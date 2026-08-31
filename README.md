# ai-deepfake-detector

> Detect AI-generated / deepfake images and videos via the **Meiya PICO AI Detection V2** protocol.
>
> 基于 Meiya PICO AI Detection V2 协议的图片/视频 AI 生成检测客户端。

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![CI](https://github.com/jack/ai-deepfake-detector/actions/workflows/test.yml/badge.svg)](https://github.com/jack/ai-deepfake-detector/actions/workflows/test.yml)
[![Python](https://img.shields.io/badge/python-3.8%20%7C%203.9%20%7C%203.10%20%7C%203.11%20%7C%203.12-blue)](https://www.python.org/)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

[English](#english) · [中文](#中文)

---

## English

### What is this?

A Python client for the **Meiya PICO Deepfake and AI-Generated Image and Video detection API** (protocol `Meiya PICO AI Detection V2`).

- 📷 **Image detection**: detect AI-generated faces, GAN artefacts, photoshop tampering
- 🎬 **Video detection**: detect deepfake videos (face swap, expression manipulation, etc.)
- 🔌 **Two endpoints**: file upload (multipart) and URL submission (JSON)
- ⚡ **Sync + async APIs**: drop-in `detect_file("photo.jpg")` or full async `DetectorClient`
- 🌐 **Web UI**: drag & drop upload / paste a link, verdict badges, face boxes, heatmap
- 🤖 **Agent Skill**: ships a standard `SKILL.md` (AgentSkills / OpenClaw / Claude Code compatible)
- 🧪 **13 integration tests** pass against the included mock backend
- 🐍 **Python 3.8–3.12** compatible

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

### Web UI

```bash
ai-deepfake-web                    # or: python -m ai_deepfake_detector.webapp
# → http://127.0.0.1:8765
```

Open the page, then drag & drop an image (or paste a public link) and hit 开始检测.
The result card shows the verdict badge, fakeProperty confidence bar, per-face
boxes drawn on the preview, optional heatmap, and the raw protocol JSON.

### Use as an Agent Skill

This repo ships a self-contained skill folder following the
[AgentSkills](https://agentskills.io/) layout (`SKILL.md` + `scripts/` +
`references/`), compatible with OpenClaw / ClawHub and Claude Code:

```bash
# OpenClaw: copy into your workspace skills folder
cp -r skills/ai-deepfake-detector ~/.openclaw/skills/

# Claude Code: copy into ~/.claude/skills/ (or <project>/.claude/skills/)
cp -r skills/ai-deepfake-detector ~/.claude/skills/
```

Set `DETECTOR_API_KEY` in the environment, then ask the agent:
"这张图片是不是 AI 生成的？" — the skill runs
`skills/ai-deepfake-detector/scripts/detect.py <file-or-url>` and reports the
verdict, confidence, and evidence (exit codes: 0=real, 1=fake, 2=uncertain, 3=error).

### Configuration

```bash
# .env
DETECTOR_API_BASE=https://aigc.ai300188.cn:9009
DETECTOR_API_KEY=dfk_your_32_char_api_key_here
DETECTOR_TIMEOUT=60
```

### Verdict logic

| Backend response      | Normalized `verdict` |
|-----------------------|----------------------|
| `label="1"`           | `fake`               |
| `label="0"`           | `real`               |
| anything else         | `uncertain`          |

`fakeProperty` (0-100) does not affect the verdict — it is surfaced as
`confidence` for reference only. `uncertain` covers invalid/missing labels.

### Documentation

- **[Protocol details](docs/protocol.md)** — full Meiya PICO AI Detection V2 spec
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

国投智能鉴真 API（协议 Meiya PICO AI Detection V2）的 Python 客户端。

- 📷 **图片检测**：识别 AI 生成人脸、GAN 伪影、PS 篡改
- 🎬 **视频检测**：识别深度伪造视频（换脸、表情操控等）
- 🔌 **两种调用方式**：文件上传（multipart）+ URL 提交（JSON）
- ⚡ **同步 + 异步 API**：一行 `detect_file("photo.jpg")` 或完整异步 `DetectorClient`
- 🌐 **Web 界面**：拖拽上传 / 粘贴链接，判定徽章、人脸框叠加、热力图
- 🤖 **Agent 技能**：内置标准 `SKILL.md`（兼容 AgentSkills / OpenClaw / Claude Code）
- 🧪 **13 个集成测试**对内置 mock 后端全部通过
- 🐍 **Python 3.8–3.12** 全版本兼容

### 安装

```bash
pip install ai-deepfake-detector
```

需要 mock 后端（开发 / CI 用）：

```bash
pip install "ai-deepfake-detector[mock]"
```

需要 Web 界面：

```bash
pip install "ai-deepfake-detector[web]"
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

### Web 界面

```bash
ai-deepfake-web                    # 或: python -m ai_deepfake_detector.webapp
# → http://127.0.0.1:8765
```

打开页面后拖拽上传图片（或粘贴公网链接），点击"开始检测"。结果页包含判定徽章、
伪造置信度进度条、原图上叠加的人脸判定框、可选热力图以及原始协议 JSON。

### 作为 Agent 技能使用

本仓库内置符合 [AgentSkills](https://agentskills.io/) 规范的自包含技能目录
（`SKILL.md` + `scripts/` + `references/`），兼容 OpenClaw / ClawHub 与 Claude Code：

```bash
# OpenClaw：复制到工作区 skills 目录
cp -r skills/ai-deepfake-detector ~/.openclaw/skills/

# Claude Code：复制到 ~/.claude/skills/（或 <项目>/.claude/skills/）
cp -r skills/ai-deepfake-detector ~/.claude/skills/
```

设置好 `DETECTOR_API_KEY` 后，直接对智能体说"这张图片是不是 AI 生成的？"，
技能会执行 `skills/ai-deepfake-detector/scripts/detect.py <文件或链接>`，
返回判定、置信度与依据（退出码：0=真实，1=伪造，2=存疑，3=错误）。

### 配置

```bash
# .env
DETECTOR_API_BASE=https://aigc.ai300188.cn:9009
DETECTOR_API_KEY=dfk_你的32位以上API_Key
DETECTOR_TIMEOUT=60
```

### 判定逻辑

| 后端响应        | 归一化 `verdict` |
|-----------------|------------------|
| `label="1"`     | `fake`           |
| `label="0"`     | `real`           |
| 其他            | `uncertain`      |

`fakeProperty`（0-100）不参与判定，仅作为 `confidence` 参考值展示；
`uncertain` 覆盖 label 无效或缺失的情况。

### 文档

- **[协议详情](docs/protocol.md)** — Meiya PICO AI Detection V2 完整规范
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

- 协议依据：《深伪_接口文档_Meiya PICO AI Detection V2.pdf》
- 技能格式：[AgentSkills](https://agentskills.io/) · [OpenClaw Skills](https://docs.openclaw.ai/tools/creating-skills)
- 问题反馈请走 [GitHub Issues](https://github.com/jack/ai-deepfake-detector/issues)
