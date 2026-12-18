"""API contract tests: GET /tools, POST /reset, and malformed request handling."""

from fastapi.testclient import TestClient

from app.store import store


def test_get_tools_catalog_and_round_trip(client: TestClient) -> None:
    res = client.get("/tools")
    assert res.status_code == 200
    tools = res.json()["tools"]
    assert len(tools) == 8

    expected_names = {
        "list_students",
        "get_roadmap",
        "list_sessions",
        "get_progress",
        "search_faqs",
        "reschedule_session",
        "escalate_to_coach",
        "log_feedback",
    }
    assert {t["name"] for t in tools} == expected_names
    for tool in tools:
        assert isinstance(tool["description"], str) and len(tool["description"]) > 20
        assert "properties" in tool["args_schema"]

    # Round-trip using schema's required fields for get_roadmap
    roadmap_spec = next(t for t in tools if t["name"] == "get_roadmap")
    assert roadmap_spec["args_schema"]["required"] == ["student_id"]
    call_res = client.post(
        "/tools/get_roadmap",
        json={"caller_id": "ST001", "role": "teen", "args": {"student_id": "ST001"}},
    )
    assert call_res.status_code == 200


def test_reset_restores_state_and_is_idempotent(client: TestClient) -> None:
    # Mutate session S005 and create an action log
    res = client.post(
        "/tools/reschedule_session",
        json={
            "caller_id": "P014",
            "role": "parent",
            "args": {"session_id": "S005", "new_datetime": "2026-12-28T17:30:00+05:30"},
        },
    )
    assert res.status_code == 200
    assert store.action_log_path.exists()

    # Reset twice in a row
    assert client.post("/reset").status_code == 200
    assert client.post("/reset").status_code == 200
    assert not store.action_log_path.exists()

    # S005 should be back to its original start time
    sess_res = client.post(
        "/tools/list_sessions",
        json={"caller_id": "P014", "role": "parent", "args": {"student_id": "ST014"}},
    )
    s005 = next(s for s in sess_res.json()["data"]["sessions"] if s["session_id"] == "S005")
    assert s005["start"] != "2026-12-28T17:30:00+05:30"


def test_request_shape_robustness(client: TestClient) -> None:
    # Missing caller_id
    r1 = client.post("/tools/list_students", json={"role": "parent", "args": {}})
    assert r1.status_code == 400
    assert r1.json()["error"]["code"] == "invalid_request"

    # Unknown role
    r2 = client.post(
        "/tools/list_students",
        json={"caller_id": "P001", "role": "admin", "args": {}},
    )
    assert r2.status_code == 400
    assert r2.json()["error"]["code"] == "invalid_request"

    # Unknown tool_name
    r3 = client.post(
        "/tools/nonexistent_tool",
        json={"caller_id": "P001", "role": "parent", "args": {}},
    )
    assert r3.status_code == 404
    assert r3.json()["error"]["code"] == "not_found"

    # Malformed JSON
    r4 = client.post(
        "/tools/list_students",
        content="{bad json",
        headers={"Content-Type": "application/json"},
    )
    assert r4.status_code == 400
    assert r4.json()["error"]["code"] == "invalid_request"

    # Extra unexpected fields in args ignored gracefully
    r5 = client.post(
        "/tools/list_students",
        json={"caller_id": "P001", "role": "parent", "args": {"unexpected": 123}},
    )
    assert r5.status_code == 200
    assert r5.json()["ok"] is True
