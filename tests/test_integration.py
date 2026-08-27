"""Integration tests against the mock backend.

These require fastapi + uvicorn. They are auto-skipped if not installed
so that ``pip install ai-deepfake-detector`` without ``[mock]`` extras
still passes tests.
"""
from __future__ import annotations
import os
import tempfile
import pytest

from ai_deepfake_detector import detect_file, detect_url, detect_batch
from ai_deepfake_detector.client import DetectorClient


pytestmark = pytest.mark.usefixtures("mock_server")


class TestDetectUrl:
    """URL detection via the mock backend."""

    def test_fake_bucket(self):
        # bucket 4 → fake
        r = detect_url(
            "https://example.com/v5.jpg",
            api_base=os.environ["MOCK_BASE_URL"],
            api_key="mock-key",
        )
        assert r.verdict == "fake"
        assert 85.0 <= r.confidence <= 94.0

    def test_real_bucket(self):
        # bucket 7 → real
        r = detect_url(
            "https://example.com/v1.jpg",
            api_base=os.environ["MOCK_BASE_URL"],
            api_key="mock-key",
        )
        assert r.verdict == "real"
        assert 10.0 <= r.confidence <= 24.0

    def test_uncertain_bucket(self):
        # bucket 9 → uncertain
        r = detect_url(
            "https://example.com/v3.jpg",
            api_base=os.environ["MOCK_BASE_URL"],
            api_key="mock-key",
        )
        assert r.verdict == "uncertain"
        assert 45.0 <= r.confidence <= 54.0

    def test_auth_fail_401(self):
        r = detect_url(
            "https://example.com/auth-fail.jpg",
            api_base=os.environ["MOCK_BASE_URL"],
            api_key="mock-key",
        )
        assert r.verdict == "error"
        assert "401" in r.reason

    def test_rate_limit_429(self):
        r = detect_url(
            "https://example.com/rate-limit.jpg",
            api_base=os.environ["MOCK_BASE_URL"],
            api_key="mock-key",
        )
        assert r.verdict == "error"
        assert "429" in r.reason

    def test_server_error_500(self):
        r = detect_url(
            "https://example.com/boom.jpg",
            api_base=os.environ["MOCK_BASE_URL"],
            api_key="mock-key",
        )
        assert r.verdict == "error"
        assert "500" in r.reason

    def test_non_json_response(self):
        r = detect_url(
            "https://example.com/bad-json.jpg",
            api_base=os.environ["MOCK_BASE_URL"],
            api_key="mock-key",
        )
        assert r.verdict == "error"
        assert "JSON" in r.reason


class TestDetectFile:
    """File upload via the mock backend."""

    def test_fake_file(self):
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
            f.write(b"fake jpg content " * 100)
            tmp_path = f.name
        try:
            r = detect_file(
                tmp_path,
                api_base=os.environ["MOCK_BASE_URL"],
                api_key="mock-key",
                end_user_id="pytest",
            )
            # Bucket for "tmpXXXX.jpg" might be any of the three
            assert r.verdict in ("fake", "real", "uncertain")
            assert r.confidence > 0
        finally:
            os.unlink(tmp_path)

    def test_missing_file(self):
        r = detect_file(
            "/nonexistent/path/to/file.jpg",
            api_base=os.environ["MOCK_BASE_URL"],
            api_key="mock-key",
        )
        assert r.verdict == "error"
        assert "不存在" in r.reason

    def test_unsupported_extension(self):
        with tempfile.NamedTemporaryFile(suffix=".xyz", delete=False) as f:
            tmp_path = f.name
        try:
            r = detect_file(
                tmp_path,
                api_base=os.environ["MOCK_BASE_URL"],
                api_key="mock-key",
            )
            assert r.verdict == "error"
            assert "无法推断" in r.reason
        finally:
            os.unlink(tmp_path)


class TestDetectBatch:
    """Batch detection."""

    def test_mixed_batch(self):
        items = [
            {"url": "https://example.com/v5.jpg", "dataType": "image"},
            {"url": "https://example.com/v1.jpg", "dataType": "image"},
            {"url": "https://example.com/auth-fail.jpg", "dataType": "image"},
        ]
        results = detect_batch(
            items,
            api_base=os.environ["MOCK_BASE_URL"],
            api_key="mock-key",
        )
        assert len(results) == 3
        assert results[0].verdict == "fake"
        assert results[1].verdict == "real"
        assert results[2].verdict == "error"


@pytest.fixture(autouse=True)
def _set_mock_url(mock_server):
    """Inject the mock server URL into env so test functions can read it."""
    os.environ["MOCK_BASE_URL"] = mock_server
    yield
