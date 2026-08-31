# Changelog

All notable changes to this project will be documented here.

## [0.2.0] - 2026-08-27

### Added
- Web UI (`ai-deepfake-web` / `python -m ai_deepfake_detector.webapp`): upload files or paste URLs, verdict badges, face boxes overlay, heatmap display
- Agent Skill support: self-contained `skills/ai-deepfake-detector/` following the AgentSkills layout (`SKILL.md` + `scripts/detect.py` + `references/protocol.md`), compatible with OpenClaw / ClawHub / Claude Code
- `[web]` extra and `ai-deepfake-web` entry point

### Changed
- **Verdict logic is now label-driven**: `label="1"` → fake, `label="0"` → real, anything else → uncertain; `fakeProperty` no longer affects the verdict and is surfaced as reference `confidence` only (breaking)
- Removed `DETECTOR_THRESHOLD_FAKE` / `DETECTOR_THRESHOLD_REAL` env vars (breaking)
- **Requires Python 3.8+** (mock/dev extras depend on FastAPI ≥ 0.100 which needs 3.8); CI matrix and classifiers updated accordingly
- Web client bypasses unstable local system proxies by default (`DETECTOR_USE_SYSTEM_PROXY=1` to restore)
- Moved pytest config into `pyproject.toml` (removed duplicate `pytest.ini`)

### Fixed
- LICENSE copyright line formatting

## [0.1.0] - 2026-08-27

### Added
- Initial release
- File upload detection (`POST /ai/deepfakeApi`)
- URL detection (`POST /ai/deepfakeApi/urlDetect`)
- Synchronous `detect_file` / `detect_url` / `detect_batch` API
- Async `DetectorClient` for long-lived connections
- CLI: `ai-deepfake-detect`
- Mock backend (`ai-deepfake-mock`) for offline development
- 13-case integration test suite covering fake / real / uncertain buckets + 4 error paths
- Python 3.8–3.12 compatibility
- Full type hints (`py.typed`)
- GitHub Actions CI across 5 Python versions
