"""Tests for get_progress."""

from fastapi.testclient import TestClient


def test_get_progress_sample_call(client: TestClient) -> None:
    res = client.post(
        "/tools/get_progress",
        json={
            "caller_id": "P012",
            "role": "parent",
            "args": {"student_id": "ST012", "from": "2026-11-01", "to": "2026-12-21"},
        },
    )
    assert res.status_code == 200
    entries = res.json()["data"]["entries"]
    assert [e["log_id"] for e in entries] == ["L045", "L046", "L047", "L048"]


def test_get_progress_open_bounds_and_dd_mm_yyyy_dates(client: TestClient) -> None:
    # ST002 has L006 with date '17/12/2026'
    from_only = client.post(
        "/tools/get_progress",
        json={"caller_id": "ST002", "role": "teen", "args": {"student_id": "ST002", "from": "2026-12-10"}},
    )
    assert from_only.status_code == 200
    ids = [e["log_id"] for e in from_only.json()["data"]["entries"]]
    assert "L006" in ids

    to_only = client.post(
        "/tools/get_progress",
        json={"caller_id": "ST002", "role": "teen", "args": {"student_id": "ST002", "to": "2026-12-10"}},
    )
    assert to_only.status_code == 200
    assert "L006" not in [e["log_id"] for e in to_only.json()["data"]["entries"]]


def test_get_progress_from_gt_to_returns_invalid_request(client: TestClient) -> None:
    res = client.post(
        "/tools/get_progress",
        json={
            "caller_id": "ST012",
            "role": "teen",
            "args": {"student_id": "ST012", "from": "2026-12-21", "to": "2026-11-01"},
        },
    )
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "invalid_request"
