"""Tests for log_feedback."""

import json

from fastapi.testclient import TestClient

from app.store import store


def test_log_feedback_sample_call(client: TestClient) -> None:
    res = client.post(
        "/tools/log_feedback",
        json={
            "caller_id": "ST010",
            "role": "teen",
            "args": {
                "student_id": "ST010",
                "text": "The last workshop was too fast. I could not finish the exercise.",
            },
        },
    )
    assert res.status_code == 200
    fb = res.json()["data"]["feedback"]
    assert fb["student_id"] == "ST010"
    assert fb["feedback_id"] == "FB-0001"

    lines = store.action_log_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    assert json.loads(lines[0])["tool"] == "log_feedback"


def test_log_feedback_whitespace_rejected(client: TestClient) -> None:
    res = client.post(
        "/tools/log_feedback",
        json={"caller_id": "ST010", "role": "teen", "args": {"student_id": "ST010", "text": "   "}},
    )
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "invalid_request"
    assert not store.action_log_path.exists()
