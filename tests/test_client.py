"""Tests for response parsing logic."""
from __future__ import annotations
import pytest

from ai_deepfake_detector.client import (
    parse_response,
    _label_to_verdict,
    infer_data_type,
)


class TestInferDataType:
    @pytest.mark.parametrize("path,expected", [
        ("photo.jpg", "image"),
        ("photo.jpeg", "image"),
        ("photo.png", "image"),
        ("photo.bmp", "image"),
        ("photo.webp", "image"),
        ("clip.mp4", "video"),
        ("clip.avi", "video"),
        ("clip.mov", "video"),
        ("clip.mkv", "video"),
        ("HTTPS://example.com/foo.JPG", "image"),
        # Query string AFTER extension (extension still recognisable)
        ("https://example.com/path.mp4?v=1", "video"),
        # Fragment-only after extension (extension still recognisable)
        ("https://example.com/path.jpg#section", "image"),
    ])
    def test_supported(self, path, expected):
        assert infer_data_type(path) == expected

    def test_unsupported_raises(self):
        with pytest.raises(ValueError):
            infer_data_type("file.xyz")


class TestLabelToVerdict:
    @pytest.mark.parametrize("label,fp,expected", [
        ("1", 95.0, "fake"),       # label=1 → fake (fp is display-only)
        ("1", 65.0, "fake"),       # label=1 → fake even with mid fp
        ("1", 0.0, "fake"),        # label=1 → fake
        ("0", 5.0, "real"),        # label=0 → real
        ("0", 35.0, "real"),       # label=0 → real even with mid fp
        ("0", 99.0, "real"),       # label=0 → real
        ("2", 50.0, "uncertain"),  # invalid label
        ("", 50.0, "uncertain"),   # missing label
    ])
    def test_labels(self, label, fp, expected):
        assert _label_to_verdict(label, fp) == expected


class TestParseResponse:
    def test_success_fake(self):
        data = {
            "status": 200, "message": "success",
            "data": {
                "key": "abc", "fakeProperty": 88.0, "label": "1",
                "faceNum": 1,
                "faceInfoList": [{"FaceRect": [0, 0, 100, 100], "FakeProperty": 88.0, "Label": "1"}],
                "heatMapBase64": "ignored",
            },
        }
        r = parse_response(data)
        assert r.verdict == "fake"
        assert r.confidence == 88.0
        assert r.face_num == 1
        assert len(r.face_info_list) == 1

    def test_success_video_no_face(self):
        data = {
            "status": 200, "message": "success",
            "data": {
                "key": "v1", "fakeProperty": 50.0, "label": "0",
                "faceNum": None, "faceInfoList": None,
            },
        }
        r = parse_response(data)
        assert r.verdict == "real"  # label=0 → real (fp=50 is display-only)
        assert r.face_num is None
        assert r.face_info_list == []

    def test_business_error(self):
        data = {"status": 400, "message": "URL 不合法", "data": None}
        r = parse_response(data)
        assert r.verdict == "error"
        assert "URL 不合法" in r.reason

    def test_missing_data_field(self):
        data = {"status": 200, "message": "success", "data": None}
        r = parse_response(data)
        # status==200 but no data → falls through, fake_property=0, label=""
        # _label_to_verdict("", 0) → "uncertain" (default fallback)
        assert r.verdict in ("uncertain", "real")
        assert r.confidence == 0.0

    def test_malformed_face_info(self):
        data = {
            "status": 200, "message": "success",
            "data": {
                "key": "x", "fakeProperty": 90.0, "label": "1",
                "faceNum": 2,
                "faceInfoList": [
                    {"FaceRect": [0, 0, 10, 10], "FakeProperty": 90.0, "Label": "1"},
                    # Malformed: FakeProperty is a non-numeric string → TypeError on float()
                    {"FaceRect": [0, 0, 10, 10], "FakeProperty": "not_a_number", "Label": "1"},
                ],
            },
        }
        r = parse_response(data)
        assert r.verdict == "fake"
        assert len(r.face_info_list) == 1  # malformed one skipped
