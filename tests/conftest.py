"""Shared pytest fixtures for the Alcovia tool service."""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client() -> TestClient:
    """Provide a fresh TestClient with reset state before and after each test."""
    with TestClient(app) as tc:
        res = tc.post("/reset")
        assert res.status_code == 200
        yield tc
        tc.post("/reset")
