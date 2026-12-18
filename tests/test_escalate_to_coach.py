"""Tests for escalate_to_coach."""

import json

from fastapi.testclient import TestClient

from app.store import store


def test_escalate_to_coach_sample_call_and_multi_coach_routing(client: TestClient) -> None:
    # ST009 -> C02
    r1 = client.post(
        "/tools/escalate_to_coach",
        json={
            "caller_id": "P009",
            "role": "parent",
            "args": {
                "student_id": "ST009",
                "reason": "mentor_change",
                "summary": "Parent asked to change Vivaan's mentor.",
            },
        },
    )
    assert r1.status_code == 200
    t1 = r1.json()["data"]["task"]
    assert t1["student_id"] == "ST009"
    assert t1["coach_id"] == "C02"
    assert t1["reason"] == "mentor_change"

    # ST001 -> C01 (verifies coach_id is derived dynamically, not hardcoded)
    r2 = client.post(
        "/tools/escalate_to_coach",
        json={
            "caller_id": "ST001",
            "role": "teen",
            "args": {
                "student_id": "ST001",
                "reason": "schedule_conflict",
                "summary": "Need to move weekday evening slot.",
            },
        },
    )
    assert r2.status_code == 200
    t2 = r2.json()["data"]["task"]
    assert t2["coach_id"] == "C01"
    assert t2["task_id"] != t1["task_id"]

    lines = store.action_log_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2
    assert json.loads(lines[0])["tool"] == "escalate_to_coach"


def test_escalate_to_coach_empty_fields_rejected(client: TestClient) -> None:
    res = client.post(
        "/tools/escalate_to_coach",
        json={
            "caller_id": "P009",
            "role": "parent",
            "args": {"student_id": "ST009", "reason": "   ", "summary": "Valid summary"},
        },
    )
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "invalid_request"
    assert not store.action_log_path.exists()
