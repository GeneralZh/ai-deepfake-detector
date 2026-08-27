# Changelog

All notable changes to this project will be documented here.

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
- Python 3.7–3.12 compatibility
- Full type hints (`py.typed`)
- GitHub Actions CI across 6 Python versions
