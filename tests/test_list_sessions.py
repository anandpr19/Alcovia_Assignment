"""Tests for list_sessions."""

from fastapi.testclient import TestClient


def test_list_sessions_sample_call(client: TestClient) -> None:
    res = client.post(
        "/tools/list_sessions",
        json={
            "caller_id": "ST001",
            "role": "teen",
            "args": {"student_id": "ST001", "status": "upcoming"},
        },
    )
    assert res.status_code == 200
    sessions = res.json()["data"]["sessions"]
    assert [s["session_id"] for s in sessions] == ["S001", "S016"]


def test_list_sessions_stale_status_cancelled_and_utc_z(client: TestClient) -> None:
    # S006 (ST002) has status='scheduled' in the past -> must NOT be in upcoming
    up_st002 = client.post(
        "/tools/list_sessions",
        json={"caller_id": "ST002", "role": "teen", "args": {"student_id": "ST002", "status": "upcoming"}},
    )
    assert up_st002.status_code == 200
    assert "S006" not in [s["session_id"] for s in up_st002.json()["data"]["sessions"]]

    # S009 (ST004) has future start but status='cancelled' -> must NOT be in upcoming
    up_st004 = client.post(
        "/tools/list_sessions",
        json={"caller_id": "ST004", "role": "teen", "args": {"student_id": "ST004", "status": "upcoming"}},
    )
    assert up_st004.status_code == 200
    assert "S009" not in [s["session_id"] for s in up_st004.json()["data"]["sessions"]]

    # S007 (ST007) has start 2026-12-21T06:00:00Z = 11:30+05:30 (> meta.now 10:00+05:30)
    up_st007 = client.post(
        "/tools/list_sessions",
        json={"caller_id": "ST007", "role": "teen", "args": {"student_id": "ST007", "status": "upcoming"}},
    )
    assert up_st007.status_code == 200
    assert "S007" in [s["session_id"] for s in up_st007.json()["data"]["sessions"]]


def test_list_sessions_invalid_status_returns_invalid_request(client: TestClient) -> None:
    res = client.post(
        "/tools/list_sessions",
        json={"caller_id": "ST001", "role": "teen", "args": {"student_id": "ST001", "status": "cancelled"}},
    )
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "invalid_request"
