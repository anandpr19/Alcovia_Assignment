"""Tests for list_students."""

from fastapi.testclient import TestClient


def test_list_students_sample_call(client: TestClient) -> None:
    res = client.post(
        "/tools/list_students",
        json={"caller_id": "P001", "role": "parent", "args": {}},
    )
    assert res.status_code == 200
    assert res.json() == {
        "ok": True,
        "data": {
            "students": [
                {
                    "student_id": "ST001",
                    "name": "Ishaan Verma",
                    "grade": 8,
                    "coach_id": "C01",
                    "status": "active",
                }
            ]
        },
    }


def test_list_students_multi_child_and_messy_name_filter(client: TestClient) -> None:
    # P004 has ST005 and ST006
    p004_res = client.post(
        "/tools/list_students",
        json={"caller_id": "P004", "role": "parent", "args": {}},
    )
    assert p004_res.status_code == 200
    assert {s["student_id"] for s in p004_res.json()["data"]["students"]} == {"ST005", "ST006"}

    # ST011 has stored name " aarav khanna"
    p011_res = client.post(
        "/tools/list_students",
        json={"caller_id": "P011", "role": "parent", "args": {"name": "aarav"}},
    )
    assert p011_res.status_code == 200
    students = p011_res.json()["data"]["students"]
    assert len(students) == 1
    assert students[0]["student_id"] == "ST011"

    # Empty match is ok: true with []
    empty_res = client.post(
        "/tools/list_students",
        json={"caller_id": "P001", "role": "parent", "args": {"name": "ZzzNoMatch"}},
    )
    assert empty_res.status_code == 200
    assert empty_res.json() == {"ok": True, "data": {"students": []}}
