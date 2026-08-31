---
name: ai-deepfake-detector
description: Detect AI-generated or deepfake images and videos via the Meiya PICO AI Detection V2 API. Use when a user asks whether a photo, screenshot, or video is AI-generated.
license: MIT
metadata:
  version: 0.2.0
  category: media-forensics
  homepage: https://github.com/jack/ai-deepfake-detector
  openclaw:
    emoji: 🔍
    primaryEnv: DETECTOR_API_KEY
    requires:
      env:
        - DETECTOR_API_KEY
      bins:
        - python
    envVars:
      - name: DETECTOR_API_KEY
        required: true
        description: 鉴真平台 API Key（dfk_ 前缀）
      - name: DETECTOR_API_BASE
        required: false
        description: API 地址，默认 https://aigc.ai300188.cn:9009
---

# AI 深伪检测（ai-deepfake-detector）

检测图片/视频是否为 AI 生成、换脸或篡改内容，基于鉴真 Meiya PICO AI Detection V2 协议。

## 何时使用

- 用户上传一张图片/视频，或给出一个公网媒体链接，询问"是不是 AI 生成的 / 是不是换脸"
- 需要对媒体内容出具真伪判定（真实 / 伪造 / 存疑）及置信度

## 如何执行

统一入口脚本（自举依赖，无需预先安装）：

```bash
python {baseDir}/scripts/detect.py <本地文件路径或公网URL> [--type image|video] [--json] [--lang zh|en]
```

- 脚本优先使用源码仓库内 `src/`（若技能随仓库分发），其次导入已安装的 `ai-deepfake-detector` 包，均不可用时自动 `pip install ai-deepfake-detector`
- 依赖环境变量 `DETECTOR_API_KEY`（缺失时会得到明确报错）
- 支持：jpg / jpeg / png / bmp / webp / mp4 / avi / mov / mkv，最大 500MB

## 结果解读

脚本 stdout 输出人话结论；`--json` 输出完整协议 JSON。退出码：

| Exit | verdict      | 含义                                        |
|------|--------------|---------------------------------------------|
| 0    | `real`       | `label="0"`，后端判定真实                   |
| 1    | `fake`       | `label="1"`，后端判定伪造                   |
| 2    | `uncertain`  | label 无效或缺失，需人工复核                |
| 3    | `error`      | 网络 / 鉴权 / 参数错误                      |

向用户汇报时包含：verdict、伪造置信度 fakeProperty（0-100，仅作参考，不参与判定）、
evidence（人脸数、热力图等依据）、流水号 key。

## 注意事项

- **判定完全由后端 label 驱动**：fakeProperty 高低不改变 verdict。截图/翻拍类图片
  （微博新闻卡片、聊天截图等）的 fakeProperty 常偏高（截图压缩伪影），汇报时应说明
  该分值仅供参考，避免用户误读
- `faceNum=null` 表示未检出可分析人脸，此时结果对"截图伪影"敏感，对人脸深伪不敏感
- 限流：每分钟 60 次、每天 1000 次（429 即触发）
- 上传内容会发送到第三方鉴真服务，涉及隐私的图片应先提醒用户
- verdict 为 `uncertain` 时建议用户补充原始出处或高清原图再测

## 深入参考

- 协议细节（端点、参数、响应字段）：`{baseDir}/references/protocol.md`
- 完整仓库与文档：https://github.com/jack/ai-deepfake-detector
