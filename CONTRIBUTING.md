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

## Code style

- Python 3.7+ compatible (no `list[int]`, no `int | None`, no `Literal` without fallback)
- Type hints on public APIs
- Functions ≤ 50 lines where reasonable
- Keep modules focused (one responsibility per file)

## Pull request process

1. Fork the repo and create a feature branch
2. Add tests for any new functionality
3. Ensure `pytest` passes on Python 3.7–3.12
4. Update docs if you change the protocol handling or public API
5. Open a PR with a clear description

## Reporting bugs

Open an issue at <https://github.com/jack/ai-deepfake-detector/issues> with:
- Python version
- OS
- Minimal reproduction script
- Full traceback (if applicable)
