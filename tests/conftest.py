"""Shared pytest fixtures.

Tests that need the mock backend will use the ``mock_server`` fixture,
which starts a uvicorn server in a thread.
"""
from __future__ import annotations
import socket
import threading
import time
import pytest


def _free_port():
    # type: () -> int
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _wait_for_port(host, port, timeout=5.0):
    # type: (str, int, float) -> bool
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with socket.create_connection((host, port), timeout=0.5):
                return True
        except OSError:
            time.sleep(0.1)
    return False


@pytest.fixture(scope="session")
def mock_server():
    """Start the mock backend on a free port and yield its base URL."""
    pytest.importorskip("fastapi")
    pytest.importorskip("uvicorn")

    import uvicorn
    from ai_deepfake_detector.mock_server import app

    host = "127.0.0.1"
    port = _free_port()

    config = uvicorn.Config(app, host=host, port=port, log_level="warning")
    server = uvicorn.Server(config)

    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    if not _wait_for_port(host, port):
        raise RuntimeError("Mock server failed to start on {h}:{p}".format(h=host, p=port))

    yield "http://{h}:{p}".format(h=host, p=port)

    server.should_exit = True
    thread.join(timeout=5)
