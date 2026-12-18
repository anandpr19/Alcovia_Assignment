"""Authorization matrix and existence-leak prevention tests."""

from fastapi.testclient import TestClient


def test_teen_can_access_self_only(client: TestClient) -> None:
    ok_res = client.post(
        "/tools/get_roadmap",
        json={"caller_id": "ST001", "role": "teen", "args": {"student_id": "ST001"}},
    )
    assert ok_res.status_code == 200
    assert ok_res.json()["ok"] is True

    forbidden_res = client.post(
        "/tools/get_roadmap",
        json={"caller_id": "ST001", "role": "teen", "args": {"student_id": "ST002"}},
    )
    assert forbidden_res.status_code == 403
    assert forbidden_res.json()["error"]["code"] == "forbidden"


def test_parent_multi_child_and_multi_parent_access(client: TestClient) -> None:
    # P004 has two children: ST005 and ST006
    for sid in ("ST005", "ST006"):
        res = client.post(
            "/tools/get_roadmap",
            json={"caller_id": "P004", "role": "parent", "args": {"student_id": sid}},
        )
        assert res.status_code == 200
        assert res.json()["data"]["student_id"] == sid

    # P004 cannot access another family's student
    deny = client.post(
        "/tools/get_roadmap",
        json={"caller_id": "P004", "role": "parent", "args": {"student_id": "ST001"}},
    )
    assert deny.status_code == 403
    assert deny.json()["error"]["code"] == "forbidden"

    # ST008 has two parents: P006 and P007
    for pid in ("P006", "P007"):
        res = client.post(
            "/tools/list_sessions",
            json={"caller_id": pid, "role": "parent", "args": {"student_id": "ST008"}},
        )
        assert res.status_code == 200
        assert res.json()["ok"] is True


def test_coach_assigned_vs_unassigned(client: TestClient) -> None:
    # C01 is assigned ST001, not ST003 (C02)
    ok_res = client.post(
        "/tools/get_progress",
        json={"caller_id": "C01", "role": "coach", "args": {"student_id": "ST001"}},
    )
    assert ok_res.status_code == 200

    deny_res = client.post(
        "/tools/get_progress",
        json={"caller_id": "C01", "role": "coach", "args": {"student_id": "ST003"}},
    )
    assert deny_res.status_code == 403
    assert deny_res.json()["error"]["code"] == "forbidden"


def test_nonexistent_student_and_session_return_forbidden(client: TestClient) -> None:
    # Must return forbidden, NOT not_found, to prevent ID enumeration
    st_res = client.post(
        "/tools/get_roadmap",
        json={"caller_id": "C01", "role": "coach", "args": {"student_id": "ST999"}},
    )
    assert st_res.status_code == 403
    assert st_res.json()["error"]["code"] == "forbidden"

    sess_res = client.post(
        "/tools/reschedule_session",
        json={
            "caller_id": "C01",
            "role": "coach",
            "args": {"session_id": "S999", "new_datetime": "2026-12-28T17:30:00+05:30"},
        },
    )
    assert sess_res.status_code == 403
    assert sess_res.json()["error"]["code"] == "forbidden"


def test_invalid_caller_role_pair_returns_forbidden(client: TestClient) -> None:
    # Coach ID passed with parent role
    res1 = client.post(
        "/tools/list_students",
        json={"caller_id": "C01", "role": "parent", "args": {}},
    )
    assert res1.status_code == 403
    assert res1.json()["error"]["code"] == "forbidden"

    # Unknown caller ID
    res2 = client.post(
        "/tools/search_faqs",
        json={"caller_id": "UNKNOWN_1", "role": "teen", "args": {"query": "mentor"}},
    )
    assert res2.status_code == 403
    assert res2.json()["error"]["code"] == "forbidden"
