"""Tests for search_faqs."""

from fastapi.testclient import TestClient


def test_search_faqs_sample_call(client: TestClient) -> None:
    res = client.post(
        "/tools/search_faqs",
        json={
            "caller_id": "ST004",
            "role": "teen",
            "args": {"query": "how long is a mentor session"},
        },
    )
    assert res.status_code == 200
    results = res.json()["data"]["results"]
    assert results[0]["faq_id"] == "F004"
    for item in results:
        assert set(item.keys()) == {"faq_id", "question", "answer", "updated_at"}


def test_search_faqs_newer_updated_at_ranks_first_on_contradictory_pairs(
    client: TestClient,
) -> None:
    reschedule_res = client.post(
        "/tools/search_faqs",
        json={"caller_id": "ST001", "role": "teen", "args": {"query": "reschedule"}},
    )
    assert reschedule_res.status_code == 200
    ids = [r["faq_id"] for r in reschedule_res.json()["data"]["results"]]
    assert ids.index("F017") < ids.index("F002")

    refund_res = client.post(
        "/tools/search_faqs",
        json={"caller_id": "P001", "role": "parent", "args": {"query": "refund"}},
    )
    assert refund_res.status_code == 200
    refund_ids = [r["faq_id"] for r in refund_res.json()["data"]["results"]]
    assert refund_ids.index("F018") < refund_ids.index("F003")


def test_search_faqs_no_match_returns_empty_list(client: TestClient) -> None:
    res = client.post(
        "/tools/search_faqs",
        json={"caller_id": "ST001", "role": "teen", "args": {"query": "quantum teleportation"}},
    )
    assert res.status_code == 200
    assert res.json() == {"ok": True, "data": {"results": []}}
