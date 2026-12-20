"""Offline test setup: keyless providers, temp vector store, no network."""

from __future__ import annotations

import os
import socket
import sys
import tempfile
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))

# app.config reads these at import time; force the keyless providers so a
# developer's .env can never switch the tests to live services.
os.environ.update({
    "LLM_PROVIDER": "mock",
    "GUARDRAILS_PROVIDER": "mock",
    "QDRANT_MODE": "local",
    "VOICE_PROVIDER": "none",
    "QDRANT_LOCAL_PATH": tempfile.mkdtemp(prefix="the26-test-qdrant-"),
})


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("tests must not open network connections")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from app.main import app

    return TestClient(app)
