"""Tests for result.py dataclasses."""
from __future__ import annotations
import json

import pytest

from ai_deepfake_detector.result import DetectorResult, FaceInfo


class TestFaceInfo:
    def test_defaults(self):
        fi = FaceInfo()
        assert fi.face_rect == []
        assert fi.fake_property == 0.0
        assert fi.label == ""

    def test_to_dict(self):
        fi = FaceInfo(face_rect=[0, 0, 10, 10], fake_property=88.5, label="1")
        d = fi.to_dict()
        assert d == {
            "face_rect": [0, 0, 10, 10],
            "fake_property": 88.5,
            "label": "1",
        }


class TestDetectorResult:
    def test_defaults(self):
        r = DetectorResult()
        assert r.verdict == "error"
        assert r.confidence == 0.0
        assert r.evidence == ""
        assert r.model == "Meiya PICO AI Detection V2"
        assert r.reason == ""
        assert r.face_num is None
        assert r.face_info_list == []
        assert r.heat_map_base64 == ""

    def test_to_json_round_trip(self):
        r = DetectorResult(verdict="fake", confidence=88.5, evidence="测试",
                          face_num=1, face_info_list=[
                              FaceInfo([0, 0, 100, 100], 88.5, "1")
                          ])
        js = r.to_json()
        d = json.loads(js)
        assert d["verdict"] == "fake"
        assert d["confidence"] == 88.5
        assert d["face_num"] == 1
        assert len(d["face_info_list"]) == 1
        assert d["face_info_list"][0]["label"] == "1"

    def test_humanize_zh(self):
        r = DetectorResult(verdict="fake", confidence=92.0)
        s = r.humanize("zh")
        assert "AI 生成" in s
        assert "92.0%" in s

    def test_humanize_en(self):
        r = DetectorResult(verdict="real", confidence=15.0)
        s = r.humanize("en")
        assert "no AI-generation traces" in s

    def test_humanize_error(self):
        r = DetectorResult(verdict="error", reason="boom")
        assert "boom" in r.humanize("zh")
        assert "boom" in r.humanize("en")

    def test_to_dict_omits_empty_heatmap(self):
        r = DetectorResult(verdict="real", confidence=10.0)
        d = r.to_dict()
        assert "heat_map_base64" not in d

    def test_to_dict_includes_heatmap_when_set(self):
        r = DetectorResult(verdict="fake", confidence=90.0, heat_map_base64="abc")
        d = r.to_dict()
        assert d["heat_map_base64"] == "abc"
