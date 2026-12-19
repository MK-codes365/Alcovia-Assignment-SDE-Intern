import json
from concurrent.futures import ThreadPoolExecutor

from app.store import DATA_DIR


EXPECTED_TOOLS = {
    "list_students",
    "get_roadmap",
    "list_sessions",
    "get_progress",
    "search_faqs",
    "reschedule_session",
    "escalate_to_coach",
    "log_feedback",
}


def test_sample_calls_match_exactly(client):
    samples = json.loads((DATA_DIR / "sample_calls.json").read_text(encoding="utf-8"))
    for sample in samples:
        client.post("/reset")
        r = client.post(f"/tools/{sample['tool']}", json=sample["request"])
        assert r.status_code == 200, f"{sample['tool']} failed: {r.text}"
        body = r.json()
        if sample["tool"] == "search_faqs":
            # sample_calls.json notes the expected FAQ must come first; other relevant ones may follow.
            expected_first = sample["response"]["data"]["results"][0]
            results = body["data"]["results"]
            assert results[0] == expected_first
            assert all(item["faq_id"] not in {"F020", "F021", "F002", "F003"} for item in results)
        else:
            assert body == sample["response"], f"Mismatch for {sample['tool']}"


def test_playground_home_serves_html(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    assert "Alcovia Tool Layer" in r.text
    assert client.get("/styles.css").status_code == 200
    assert client.get("/app.js").status_code == 200


def test_get_tools_returns_all_schemas(client):
    r = client.get("/tools")
    assert r.status_code == 200
    tools = r.json()["tools"]
    assert {t["name"] for t in tools} == EXPECTED_TOOLS
    for t in tools:
        assert len(t["description"]) > 40
        schema = t["input_schema"]
        assert schema["type"] == "object"
        assert schema.get("additionalProperties") is False
        if t["name"] == "get_progress":
            assert "from" in schema["properties"]
            assert "to" in schema["properties"]


def test_unknown_tool_and_malformed_requests_use_standard_envelope(client):
    r = client.post("/tools/delete_everything", json={"caller_id": "P001", "role": "parent", "args": {}})
    assert r.status_code == 404
    assert r.json()["ok"] is False
    assert r.json()["error"]["code"] == "not_found"

    # Missing caller_id/role uses our error format, not FastAPI's default {"detail": ...}.
    r2 = client.post("/tools/list_students", json={"args": {}})
    assert r2.status_code == 400
    assert r2.json()["ok"] is False
    assert r2.json()["error"]["code"] == "invalid_request"
    assert "detail" not in r2.json()

    # Broken JSON body also returns the standard envelope.
    r3 = client.post(
        "/tools/list_students",
        content=b"{not json",
        headers={"Content-Type": "application/json"},
    )
    assert r3.status_code == 400
    assert r3.json()["ok"] is False
    assert r3.json()["error"]["code"] == "invalid_request"


def test_concurrent_reschedules_to_same_mentor_slot_only_one_wins(client):
    # S001 (ST001) and S002 (ST005) both use mentor M01.
    target = "2026-12-28T16:00:00+05:30"
    payloads = [
        ("reschedule_session", {"caller_id": "P001", "role": "parent", "args": {"session_id": "S001", "new_datetime": target}}),
        ("reschedule_session", {"caller_id": "P004", "role": "parent", "args": {"session_id": "S002", "new_datetime": target}}),
    ]

    def send(item):
        return client.post(f"/tools/{item[0]}", json=item[1]).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = sorted(pool.map(send, payloads))
    assert statuses == [200, 400]
