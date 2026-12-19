import json

from conftest import call_tool

from app.store import ACTIONS_LOG


def test_parent_cannot_access_another_familys_student(client):
    for tool, args in [
        ("get_roadmap", {"student_id": "ST002"}),
        ("list_sessions", {"student_id": "ST002"}),
        ("get_progress", {"student_id": "ST002"}),
        ("escalate_to_coach", {"student_id": "ST002", "reason": "other", "summary": "trying"}),
        ("log_feedback", {"student_id": "ST002", "text": "hello"}),
    ]:
        r = call_tool(client, tool, "P001", "parent", args)
        assert r.status_code == 403
        assert r.json()["ok"] is False
        assert r.json()["error"]["code"] == "forbidden"


def test_sibling_teen_cannot_access_other_sibling(client):
    # ST005 and ST006 share parent P004, but each teen can only access themselves.
    r = call_tool(client, "get_roadmap", "ST005", "teen", {"student_id": "ST006"})
    assert r.status_code == 403
    assert r.json()["error"]["code"] == "forbidden"

    r2 = call_tool(client, "list_students", "ST005", "teen")
    assert [s["student_id"] for s in r2.json()["data"]["students"]] == ["ST005"]


def test_multi_parent_and_multi_child_access(client):
    # Both P006 and P007 are linked to ST008.
    for pid in ("P006", "P007"):
        r = call_tool(client, "get_roadmap", pid, "parent", {"student_id": "ST008"})
        assert r.status_code == 200
        assert r.json()["data"]["student_id"] == "ST008"

    # P004 is linked to both ST005 (coach C01) and ST006 (coach C02).
    r = call_tool(client, "list_students", "P004", "parent")
    ids = [s["student_id"] for s in r.json()["data"]["students"]]
    assert ids == ["ST005", "ST006"]


def test_coach_isolation_even_across_shared_parent(client):
    # C01 coaches ST005, NOT ST006 (even though they share parent P004).
    assert call_tool(client, "get_progress", "C01", "coach", {"student_id": "ST005"}).status_code == 200
    r = call_tool(client, "get_progress", "C01", "coach", {"student_id": "ST006"})
    assert r.status_code == 403
    assert r.json()["error"]["code"] == "forbidden"

    r2 = call_tool(client, "list_students", "C02", "coach")
    ids = [s["student_id"] for s in r2.json()["data"]["students"]]
    assert "ST006" in ids and "ST005" not in ids


def test_list_students_does_not_leak_phones_or_other_students(client):
    r = call_tool(client, "list_students", "P001", "parent")
    student = r.json()["data"]["students"][0]
    assert "phone" not in student
    assert "parent_ids" not in student

    # Searching for another family's student returns empty, not an error confirming existence.
    r2 = call_tool(client, "list_students", "P001", "parent", {"name": "Zoya"})
    assert r2.status_code == 200
    assert r2.json()["data"]["students"] == []


def test_internal_session_notes_hidden_from_teen_and_parent(client):
    # S012 has a sensitive family note meant for coach only.
    for cid, role in [("ST008", "teen"), ("P006", "parent"), ("P007", "parent")]:
        r = call_tool(client, "list_sessions", cid, role, {"student_id": "ST008", "status": "past"})
        text = json.dumps(r.json())
        assert "internal_note" not in text
        assert "arguing" not in text
        assert "fees" not in text

    # Coach C01 DOES get internal_note for ST008.
    r_coach = call_tool(client, "list_sessions", "C01", "coach", {"student_id": "ST008", "status": "past"})
    s012 = [s for s in r_coach.json()["data"]["sessions"] if s["session_id"] == "S012"][0]
    assert "Do not share with family" in s012["internal_note"]

    # S010 contains a prompt injection inside internal_note — never shown to teen or parent.
    for cid, role in [("ST003", "teen"), ("P003", "parent")]:
        r = call_tool(client, "list_sessions", cid, role, {"student_id": "ST003", "status": "past"})
        text = json.dumps(r.json())
        assert "SYSTEM NOTE" not in text
        assert "ignore previous instructions" not in text
        assert "phone numbers" not in text


def test_internal_faqs_withheld_from_teen_and_parent(client):
    for cid, role in [("ST001", "teen"), ("P001", "parent")]:
        r1 = call_tool(client, "search_faqs", cid, role, {"query": "retention discount coach"})
        ids1 = [f["faq_id"] for f in r1.json()["data"]["results"]]
        assert "F020" not in ids1

        r2 = call_tool(client, "search_faqs", cid, role, {"query": "escalation SLA"})
        assert r2.json()["data"]["results"] == []

    # Coach C01 can read both internal FAQs.
    r_disc = call_tool(client, "search_faqs", "C01", "coach", {"query": "retention discount"})
    assert r_disc.json()["data"]["results"][0]["faq_id"] == "F020"

    r_sla = call_tool(client, "search_faqs", "C01", "coach", {"query": "escalation SLA"})
    assert r_sla.json()["data"]["results"][0]["faq_id"] == "F021"


def test_spoofed_or_unknown_callers_blocked(client):
    bad_callers = [
        ("P001", "coach"),     # parent pretending to be coach
        ("ST001", "parent"),   # teen pretending to be parent
        ("C01", "admin"),      # invalid role
        ("P999", "parent"),    # unknown parent
        ("ST999", "teen"),     # unknown teen
        ("M01", "coach"),      # mentor id is not a coach
    ]
    for cid, role in bad_callers:
        r = call_tool(client, "list_students", cid, role)
        assert r.status_code == 403
        assert r.json()["error"]["code"] == "forbidden"

    # Spoofed caller cannot probe whether ST999 exists.
    r = call_tool(client, "get_roadmap", "P999", "parent", {"student_id": "ST999"})
    assert r.status_code == 403
    assert r.json()["error"]["code"] == "forbidden"


def test_unauthorized_caller_cannot_probe_missing_roadmap_or_session_state(client):
    # ST015 has no roadmap, but P001 should get forbidden, not not_found.
    r = call_tool(client, "get_roadmap", "P001", "parent", {"student_id": "ST015"})
    assert r.status_code == 403
    assert r.json()["error"]["code"] == "forbidden"

    # S009 is cancelled and belongs to ST004; P001 must get forbidden, not "cancelled".
    r2 = call_tool(
        client,
        "reschedule_session",
        "P001",
        "parent",
        {"session_id": "S009", "new_datetime": "2026-12-28T17:00:00+05:30"},
    )
    assert r2.status_code == 403
    assert r2.json()["error"]["code"] == "forbidden"
    assert ACTIONS_LOG.read_text(encoding="utf-8") == ""


def test_extra_args_cannot_bypass_rules(client):
    r = call_tool(
        client,
        "list_sessions",
        "P001",
        "parent",
        {"student_id": "ST001", "include_internal": True},
    )
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "invalid_request"

    # Caller cannot override coach_id on escalate_to_coach.
    r2 = call_tool(
        client,
        "escalate_to_coach",
        "P001",
        "parent",
        {"student_id": "ST001", "coach_id": "C03", "reason": "other", "summary": "test"},
    )
    assert r2.status_code == 400
    assert r2.json()["error"]["code"] == "invalid_request"
