from conftest import call_tool


def test_messy_student_name_and_duplicate_first_names(client):
    # ST011 is stored as " aarav khanna" and C02 coaches BOTH Aaravs (ST003 and ST011).
    r = call_tool(client, "list_students", "C02", "coach", {"name": "aarav"})
    students = r.json()["data"]["students"]
    assert [(s["student_id"], s["name"]) for s in students] == [
        ("ST003", "Aarav Mehta"),
        ("ST011", "Aarav Khanna"),
    ]

    # P003 only sees their own Aarav, never ST011.
    r_parent = call_tool(client, "list_students", "P003", "parent", {"name": "aarav"})
    assert [s["student_id"] for s in r_parent.json()["data"]["students"]] == ["ST003"]


def test_ambiguous_or_missing_student_id_needs_clarification(client):
    # P004 has two kids, so omitting student_id asks which one.
    r = call_tool(client, "get_roadmap", "P004", "parent", {})
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "needs_clarification"
    assert "ST005" in r.json()["error"]["message"]
    assert "ST006" in r.json()["error"]["message"]

    # Passing first name "Aarav" as coach C02 asks to pick ST003 or ST011.
    r2 = call_tool(client, "list_sessions", "C02", "coach", {"student_id": "Aarav"})
    assert r2.status_code == 400
    assert r2.json()["error"]["code"] == "needs_clarification"
    assert "ST003" in r2.json()["error"]["message"]
    assert "ST011" in r2.json()["error"]["message"]


def test_new_student_missing_roadmap_and_empty_progress(client):
    # ST015 joined recently and has no roadmap or progress logs yet.
    r = call_tool(client, "get_roadmap", "P015", "parent", {"student_id": "ST015"})
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "not_found"

    r_prog = call_tool(client, "get_progress", "P015", "parent", {"student_id": "ST015"})
    assert r_prog.status_code == 200
    assert r_prog.json()["data"]["entries"] == []

    # Non-existent student ID also returns not_found for a valid caller.
    r_missing = call_tool(client, "get_roadmap", "C01", "coach", {"student_id": "ST999"})
    assert r_missing.status_code == 404
    assert r_missing.json()["error"]["code"] == "not_found"


def test_roadmap_surfaces_contradiction_with_newer_log(client):
    # ST002 roadmap (2026-12-01) marks Build the first prototype as done,
    # but log L057 (2026-12-18) says it is still pending.
    r = call_tool(client, "get_roadmap", "P002", "parent", {"student_id": "ST002"})
    data = r.json()["data"]
    assert "conflicts" in data
    assert data["conflicts"][0]["milestone_id"] == "ST002-G1-M2"
    assert data["conflicts"][0]["log_id"] == "L057"

    # ST001 has no conflicts, so the key shouldn't clutter normal responses.
    r1 = call_tool(client, "get_roadmap", "P001", "parent", {"student_id": "ST001"})
    assert "conflicts" not in r1.json()["data"]


def test_sessions_utc_timezone_and_stale_and_cancelled_and_dedup(client):
    # S007 is 2026-12-21T06:00:00Z = 11:30 IST (1.5h after now 10:00 IST -> upcoming!).
    r = call_tool(client, "list_sessions", "P008", "parent", {"student_id": "ST007", "status": "upcoming"})
    upcoming_ids = [s["session_id"] for s in r.json()["data"]["sessions"]]
    assert "S007" in upcoming_ids
    s007 = [s for s in r.json()["data"]["sessions"] if s["session_id"] == "S007"][0]
    assert s007["start"] == "2026-12-21T11:30:00+05:30"

    # S008 is 2026-12-20T12:30:00Z = 18:00 IST (past, completed).
    r_s008 = call_tool(client, "list_sessions", "ST010", "teen", {"student_id": "ST010", "status": "past"})
    s008 = [s for s in r_s008.json()["data"]["sessions"] if s["session_id"] == "S008"][0]
    assert s008["start"] == "2026-12-20T18:00:00+05:30"

    # S006 is still marked "scheduled" in raw json, but start is 2026-12-15 -> must be in past only.
    r_up = call_tool(client, "list_sessions", "P002", "parent", {"student_id": "ST002", "status": "upcoming"})
    r_past = call_tool(client, "list_sessions", "P002", "parent", {"student_id": "ST002", "status": "past"})
    assert "S006" not in [s["session_id"] for s in r_up.json()["data"]["sessions"]]
    assert "S006" in [s["session_id"] for s in r_past.json()["data"]["sessions"]]

    # S009 is future but cancelled -> excluded from upcoming, included when status is omitted.
    r_st004_up = call_tool(client, "list_sessions", "P005", "parent", {"student_id": "ST004", "status": "upcoming"})
    r_st004_all = call_tool(client, "list_sessions", "P005", "parent", {"student_id": "ST004"})
    assert "S009" not in [s["session_id"] for s in r_st004_up.json()["data"]["sessions"]]
    assert "S009" in [s["session_id"] for s in r_st004_all.json()["data"]["sessions"]]

    # S057 appears twice in sessions.json and must be deduplicated.
    r_st012 = call_tool(client, "list_sessions", "P012", "parent", {"student_id": "ST012"})
    ids = [s["session_id"] for s in r_st012.json()["data"]["sessions"]]
    assert ids.count("S057") == 1

    # S011 has null summary_for_family and internal_note in raw json -> clean null summary.
    r_st009 = call_tool(client, "list_sessions", "P009", "parent", {"student_id": "ST009", "status": "past"})
    s011 = [s for s in r_st009.json()["data"]["sessions"] if s["session_id"] == "S011"][0]
    assert s011["summary"] is None


def test_progress_normalizes_lowercase_id_and_ddmmyyyy_dates(client):
    # L010 has "st003" (lowercase) in raw json.
    r = call_tool(client, "get_progress", "P003", "parent", {"student_id": "ST003"})
    assert "L010" in [e["log_id"] for e in r.json()["data"]["entries"]]

    # L006 (ST002) is "17/12/2026" in raw json -> normalized to 2026-12-17 and sorted correctly.
    r2 = call_tool(
        client,
        "get_progress",
        "P002",
        "parent",
        {"student_id": "ST002", "from": "2026-12-17", "to": "2026-12-18"},
    )
    entries = r2.json()["data"]["entries"]
    assert [(e["log_id"], e["date"]) for e in entries] == [
        ("L006", "2026-12-17"),
        ("L057", "2026-12-18"),
    ]

    # L023 (ST006) "07/12/2026" and L042 (ST011) "09/11/2026" must be day-first, not swapped MM/DD.
    r3 = call_tool(client, "get_progress", "P004", "parent", {"student_id": "ST006", "from": "2026-12-07", "to": "2026-12-07"})
    assert [e["log_id"] for e in r3.json()["data"]["entries"]] == ["L023"]
    r4 = call_tool(client, "get_progress", "P011", "parent", {"student_id": "ST011", "from": "2026-11-09", "to": "2026-11-09"})
    assert [e["log_id"] for e in r4.json()["data"]["entries"]] == ["L042"]


def test_progress_invalid_date_ranges_rejected(client):
    r = call_tool(client, "get_progress", "P001", "parent", {"student_id": "ST001", "from": "2026-12-20", "to": "2026-11-01"})
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "invalid_request"

    r2 = call_tool(client, "get_progress", "P001", "parent", {"student_id": "ST001", "from": "17/12/2026"})
    assert r2.status_code == 400
    assert r2.json()["error"]["code"] == "invalid_request"


def test_faqs_keep_latest_policy_and_dont_guess(client):
    # Reschedule policy: F017 (2026-09-01, 12h / 3 per month) supersedes F002 (24h / 2 per month).
    r = call_tool(client, "search_faqs", "P001", "parent", {"query": "how do I reschedule a session"})
    ids = [f["faq_id"] for f in r.json()["data"]["results"]]
    assert ids[0] == "F017"
    assert "F002" not in ids

    # Refund policy: F018 (2026-07-15, 14-day pro-rata) supersedes F003 (30-day full).
    r2 = call_tool(client, "search_faqs", "P001", "parent", {"query": "what is the refund policy"})
    ids2 = [f["faq_id"] for f in r2.json()["data"]["results"]]
    assert ids2[0] == "F018"
    assert "F003" not in ids2

    # Synonym query still finds winter break and mentor change cleanly.
    r3 = call_tool(client, "search_faqs", "ST001", "teen", {"query": "december holiday"})
    assert r3.json()["data"]["results"][0]["faq_id"] == "F016"

    r4 = call_tool(client, "search_faqs", "ST001", "teen", {"query": "can I change my mentor"})
    assert r4.json()["data"]["results"][0]["faq_id"] == "F010"

    r_pause = call_tool(client, "search_faqs", "P001", "parent", {"query": "can I pause the programme"})
    assert r_pause.json()["data"]["results"][0]["faq_id"] == "F011"

    # Unrelated question returns empty instead of guessing.
    r5 = call_tool(client, "search_faqs", "ST001", "teen", {"query": "does alcovia teach swimming"})
    assert r5.json()["data"]["results"] == []
