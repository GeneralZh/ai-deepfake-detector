"""CLI smoke tests."""
from __future__ import annotations
import subprocess
import sys


def test_cli_help():
    """CLI --help exits 0 and shows the prog name."""
    result = subprocess.run(
        [sys.executable, "-m", "ai_deepfake_detector", "--help"],
        capture_output=True, text=True, timeout=10,
    )
    assert result.returncode == 0
    assert "ai-deepfake-detect" in result.stdout
    assert "--mock" in result.stdout
    assert "--json-only" in result.stdout
