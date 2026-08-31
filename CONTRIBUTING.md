# Contributing

Contributions are welcome! Here's how to get started:

## Setup

```bash
git clone https://github.com/jack/ai-deepfake-detector
cd ai-deepfake-detector
python -m pip install -e ".[dev]"
cp .env.example .env  # then edit DETECTOR_API_KEY
```

## Run the mock backend (for development)

```bash
ai-deepfake-mock
# or: python -m ai_deepfake_detector.mock_server
```

The mock listens on `http://127.0.0.1:8768`. To point your client at it:

```bash
DETECTOR_API_BASE=http://127.0.0.1:8768 python examples/detect_image.py test.jpg
```

## Run tests

```bash
pytest -v tests/
```

## Web UI development

```bash
ai-deepfake-web --port 8765        # 或 python -m ai_deepfake_detector.webapp
```

上传的文件落在 `./uploads/`（已 gitignore）。前端页面内嵌在
`src/ai_deepfake_detector/webapp.py` 的 `PAGE` 字符串中，改完重启即可。

## Agent Skill (skills/)

`skills/ai-deepfake-detector/` 遵循 [AgentSkills](https://agentskills.io/) 规范：

- `SKILL.md`：YAML frontmatter（`name`/`description` 必填，`metadata.openclaw` 声明依赖）+ 智能体指令；`description` 保持单行
- `scripts/detect.py`：自举入口（仓库 src → 已装包 → 自动 pip install），修改后请在本仓库根目录和复制到临时目录两种场景下各跑一次
- `references/protocol.md`：自包含协议摘要，与 `docs/protocol.md` 保持同步

## Code style

- Python 3.8+ compatible (no `list[int]`, no `int | None`, no `Literal` without fallback)
- Type hints on public APIs
- Functions ≤ 50 lines where reasonable
- Keep modules focused (one responsibility per file)

## Pull request process

1. Fork the repo and create a feature branch
2. Add tests for any new functionality
3. Ensure `pytest` passes on Python 3.8–3.12
4. Update docs if you change the protocol handling or public API
5. Open a PR with a clear description

## Reporting bugs

Open an issue at <https://github.com/jack/ai-deepfake-detector/issues> with:
- Python version
- OS
- Minimal reproduction script
- Full traceback (if applicable)
