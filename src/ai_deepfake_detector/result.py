"""DetectorResult: unified output dataclass.

Wraps the raw v260829 protocol response into a normalized
``verdict`` + ``confidence`` + ``evidence`` triple, plus optional
metadata for face boxes and heatmap (PNG base64).
"""
from __future__ import annotations


class FaceInfo:
    """Single face detection result (only for image inputs).

    Attributes:
        face_rect: [x, y, width, height] from the protocol.
        fake_property: 0-100 confidence that this face is fake.
        label: "0" (real) or "1" (fake) per protocol.
    """

    def __init__(self, face_rect=None, fake_property=0.0, label=""):
        # type: (list, float, str) -> None
        self.face_rect = face_rect if face_rect is not None else []
        self.fake_property = fake_property
        self.label = label  # "0"=real, "1"=fake

    def to_dict(self):
        # type: () -> dict
        return {
            "face_rect": list(self.face_rect),
            "fake_property": self.fake_property,
            "label": self.label,
        }


class DetectorResult:
    """Unified detection result (output contract).

    Attributes:
        verdict: One of ``"real"``, ``"fake"``, ``"uncertain"``, ``"error"``.
        confidence: 0-100 (the ``fakeProperty`` field from the protocol).
        evidence: Short human-readable evidence summary.
        model: Backend model version (e.g. ``"v260829"``).
        reason: Populated only when ``verdict == "error"``.
        key: Backend UUID for this detection.
        label: Raw protocol label ("0" or "1").
        face_num: Detected face count (image only; None for video).
        face_info_list: List of :class:`FaceInfo` (image only).
        heat_map_base64: Optional PNG heatmap (image only).
        raw: Original protocol response (for debugging).
    """

    def __init__(
        self,
        verdict="error",
        confidence=0.0,
        evidence="",
        model="v260829",
        reason="",
        key="",
        label="",
        face_num=None,
        face_info_list=None,
        heat_map_base64="",
        raw=None,
    ):
        # type: (str, float, str, str, str, str, str, int, list, str, dict) -> None
        self.verdict = verdict
        self.confidence = confidence
        self.evidence = evidence
        self.model = model
        self.reason = reason
        self.key = key
        self.label = label
        self.face_num = face_num
        self.face_info_list = face_info_list if face_info_list is not None else []
        self.heat_map_base64 = heat_map_base64
        self.raw = raw if raw is not None else {}

    def to_dict(self):
        # type: () -> dict
        d = {
            "verdict": self.verdict,
            "confidence": self.confidence,
            "evidence": self.evidence,
            "model": self.model,
            "reason": self.reason,
            "key": self.key,
            "label": self.label,
            "face_num": self.face_num,
            "face_info_list": [
                fi.to_dict() if hasattr(fi, "to_dict") else fi
                for fi in self.face_info_list
            ],
            "raw": self.raw,
        }
        if self.heat_map_base64:
            d["heat_map_base64"] = self.heat_map_base64
        return d

    def to_json(self):
        # type: () -> str
        import json
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

    def humanize(self, language="zh"):
        # type: (str) -> str
        """Render a human-friendly verdict string.

        language: ``"zh"`` (default) or ``"en"``.
        """
        if self.verdict == "fake":
            if language == "en":
                return (
                    "⚠️ Verdict: highly suspected AI-generated "
                    "(confidence {conf:.1f}%)\n"
                    "Evidence: {ev}\n"
                    "Suggest verifying the original source."
                ).format(conf=self.confidence, ev=self.evidence or "fakeProperty above threshold")
            return (
                "⚠️ 判定：高度疑似 AI 生成（置信度 {conf:.1f}%）\n"
                "技术依据：{ev}\n"
                "建议：核实原始出处，不要直接采信"
            ).format(conf=self.confidence, ev=self.evidence or "fakeProperty 高于阈值")
        if self.verdict == "real":
            if language == "en":
                return (
                    "✓ Verdict: no AI-generation traces detected "
                    "(confidence {conf:.1f}%)\n"
                    "Evidence: {ev}"
                ).format(conf=self.confidence, ev=self.evidence or "fakeProperty below threshold")
            return (
                "✓ 判定：未检出 AI 生成痕迹（置信度 {conf:.1f}%）\n"
                "技术依据：{ev}"
            ).format(conf=self.confidence, ev=self.evidence or "fakeProperty 低于阈值")
        if self.verdict == "uncertain":
            if language == "en":
                return (
                    "❓ Verdict: unable to determine (confidence {conf:.1f}%)\n"
                    "Reason: {ev}\nSuggest manual review."
                ).format(conf=self.confidence, ev=self.evidence or "fakeProperty in uncertainty range")
            return (
                "❓ 判定：未能确定真伪（置信度 {conf:.1f}%）\n"
                "原因：{ev}\n建议：人工复核"
            ).format(conf=self.confidence, ev=self.evidence or "fakeProperty 处于不确定区间")
        if language == "en":
            return "❌ Detection failed: {r}".format(r=self.reason)
        return "❌ 检测失败：{r}".format(r=self.reason)
