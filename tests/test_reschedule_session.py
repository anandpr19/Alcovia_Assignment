"""Tests for reschedule_session."""

import json

from fastapi.testclient import TestClient

from app.store import store


def test_reschedule_session_sample_call_and_persistence(client: TestClient) -> None:
    new_dt = "2026-12-28T17:30:00+05:30"
    res = client.post(
        "/tools/reschedule_session",
        json={
            "caller_id": "P014",
            "role": "parent",
            "args": {"session_id": "S005", "new_datetime": new_dt},
        },
    )
    assert res.status_code == 200
    session = res.json()["data"]["session"]
    assert session["session_id"] == "S005"
    assert session["start"] == new_dt

    # Subsequent list_sessions reflects the updated start time
    list_res = client.post(
        "/tools/list_sessions",
        json={"caller_id": "P014", "role": "parent", "args": {"student_id": "ST014"}},
    )
    s005 = next(s for s in list_res.json()["data"]["sessions"] if s["session_id"] == "S005")
    assert s005["start"] == new_dt

    # Exactly one action log line written
    lines = store.action_log_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    assert json.loads(lines[0])["tool"] == "reschedule_session"


def test_reschedule_session_rejects_past_and_cancelled(client: TestClient) -> None:
    # Past datetime relative to meta.now (2026-12-21T10:00:00+05:30)
    past_res = client.post(
        "/tools/reschedule_session",
        json={
            "caller_id": "P014",
            "role": "parent",
            "args": {"session_id": "S005", "new_datetime": "2026-12-20T10:00:00+05:30"},
        },
    )
    assert past_res.status_code == 400
    assert past_res.json()["error"]["code"] == "invalid_request"

    # Cancelled session S009 (ST004)
    cancel_res = client.post(
        "/tools/reschedule_session",
        json={
            "caller_id": "ST004",
            "role": "teen",
            "args": {"session_id": "S009", "new_datetime": "2026-12-29T10:00:00+05:30"},
        },
    )
    assert cancel_res.status_code == 400
    assert cancel_res.json()["error"]["code"] == "invalid_request"
    assert not store.action_log_path.exists()
