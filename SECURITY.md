# Security Policy

## Supported Versions

| Version | Supported          |
|---------|--------------------|
| 0.2.x   | :white_check_mark: |
| < 0.2   | :x:                |

## Reporting a Vulnerability

请通过 [GitHub Security Advisories](https://github.com/jack/ai-deepfake-detector/security/advisories/new)
私下报告安全问题，不要直接开公开 Issue。

- 响应时间：72 小时内确认，7 天内给出修复计划
- 请附最小复现步骤与影响评估

## 安全注意事项（使用者）

- **不要**把 `DETECTOR_API_KEY` 提交进仓库或写进日志；使用 `.env`（已 gitignore）或环境变量注入
- 上传的媒体文件会被发送到第三方鉴真服务端处理，敏感内容请自行评估
- `webapp.py` 仅供本机/内网使用，未内置鉴权，不要直接暴露到公网
