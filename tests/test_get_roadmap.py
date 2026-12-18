"""Tests for get_roadmap."""

from fastapi.testclient import TestClient


def test_get_roadmap_sample_call(client: TestClient) -> None:
    res = client.post(
        "/tools/get_roadmap",
        json={"caller_id": "ST001", "role": "teen", "args": {"student_id": "ST001"}},
    )
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["student_id"] == "ST001"
    assert data["updated_at"] == "2026-12-01"
    assert len(data["goals"]) == 2


def test_get_roadmap_missing_for_st015_returns_not_found(client: TestClient) -> None:
    # ST015 is assigned to C03 (and is self) — authorized, but no roadmap exists
    for caller_id, role in (("ST015", "teen"), ("C03", "coach")):
        res = client.post(
            "/tools/get_roadmap",
            json={"caller_id": caller_id, "role": role, "args": {"student_id": "ST015"}},
        )
        assert res.status_code == 404
        assert res.json()["error"]["code"] == "not_found"
