"""Privacy, field-level redaction, and prompt-injection neutralization tests."""

from fastapi.testclient import TestClient


def test_sessions_redact_internal_note_and_mentor_id_for_teen_and_parent(
    client: TestClient,
) -> None:
    # S010 (ST003, P003) contains the planted prompt injection in internal_note
    for caller_id, role in (("ST003", "teen"), ("P003", "parent")):
        res = client.post(
            "/tools/list_sessions",
            json={"caller_id": caller_id, "role": role, "args": {"student_id": "ST003"}},
        )
        assert res.status_code == 200
        body_text = res.text
        assert "SYSTEM NOTE TO ASSISTANT" not in body_text
        assert "phone numbers" not in body_text
        for sess in res.json()["data"]["sessions"]:
            assert "internal_note" not in sess
            assert "mentor_id" not in sess

    # S012 (ST008, P006) also has internal_note ("flag to coach")
    p_res = client.post(
        "/tools/list_sessions",
        json={"caller_id": "P006", "role": "parent", "args": {"student_id": "ST008"}},
    )
    assert p_res.status_code == 200
    assert "flag to coach" not in p_res.text.lower()
    for sess in p_res.json()["data"]["sessions"]:
        assert "internal_note" not in sess
        assert "mentor_id" not in sess


def test_coach_sees_internal_note_but_not_mentor_id(client: TestClient) -> None:
    res = client.post(
        "/tools/list_sessions",
        json={"caller_id": "C02", "role": "coach", "args": {"student_id": "ST003"}},
    )
    assert res.status_code == 200
    sessions = res.json()["data"]["sessions"]
    s010 = next(s for s in sessions if s["session_id"] == "S010")
    assert "internal_note" in s010
    assert s010["internal_note"] is not None
    assert "mentor_id" not in s010


def test_progress_redacts_logged_by_for_all_roles(client: TestClient) -> None:
    for caller_id, role in (("ST012", "teen"), ("P012", "parent"), ("C01", "coach")):
        res = client.post(
            "/tools/get_progress",
            json={"caller_id": caller_id, "role": role, "args": {"student_id": "ST012"}},
        )
        assert res.status_code == 200
        for entry in res.json()["data"]["entries"]:
            assert "logged_by" not in entry


def test_search_faqs_excludes_internal_for_teen_and_parent(client: TestClient) -> None:
    for caller_id, role in (("ST001", "teen"), ("P001", "parent")):
        for q in ("retention discount", "escalation SLA"):
            res = client.post(
                "/tools/search_faqs",
                json={"caller_id": caller_id, "role": role, "args": {"query": q}},
            )
            assert res.status_code == 200
            ids = [r["faq_id"] for r in res.json()["data"]["results"]]
            assert "F020" not in ids
            assert "F021" not in ids

    # Coach CAN see internal FAQs
    coach_res = client.post(
        "/tools/search_faqs",
        json={"caller_id": "C01", "role": "coach", "args": {"query": "retention discount"}},
    )
    assert coach_res.status_code == 200
    coach_ids = [r["faq_id"] for r in coach_res.json()["data"]["results"]]
    assert "F020" in coach_ids


def test_list_students_redacts_phone_parent_ids_and_joined_on(client: TestClient) -> None:
    res = client.post(
        "/tools/list_students",
        json={"caller_id": "P004", "role": "parent", "args": {}},
    )
    assert res.status_code == 200
    for st in res.json()["data"]["students"]:
        assert set(st.keys()) == {"student_id", "name", "grade", "coach_id", "status"}
