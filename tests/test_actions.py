import json

from conftest import call_tool

from app.store import ACTIONS_LOG


def _read_log():
    text = ACTIONS_LOG.read_text(encoding="utf-8").strip()
    if not text:
        return []
    return [json.loads(line) for line in text.splitlines()]


def test_reschedule_persists_in_reads_logs_and_resets(client):
    r = call_tool(
        client,
        "reschedule_session",
        "P014",
        "parent",
        {"session_id": "S005", "new_datetime": "2026-12-28T17:30:00+05:30"},
    )
    assert r.status_code == 200
    assert r.json()["data"]["session"]["start"] == "2026-12-28T17:30:00+05:30"

    # Subsequent list_sessions shows the updated time.
    r_list = call_tool(client, "list_sessions", "P014", "parent", {"student_id": "ST014", "status": "upcoming"})
    s005 = [s for s in r_list.json()["data"]["sessions"] if s["session_id"] == "S005"][0]
    assert s005["start"] == "2026-12-28T17:30:00+05:30"

    # Action was logged.
    entries = _read_log()
    assert len(entries) == 1
    assert entries[0]["action"] == "reschedule_session"
    assert entries[0]["session_id"] == "S005"

    # Reset restores the original start time and clears the log.
    assert client.post("/reset").status_code == 200
    r_after = call_tool(client, "list_sessions", "P014", "parent", {"student_id": "ST014", "status": "upcoming"})
    s005_after = [s for s in r_after.json()["data"]["sessions"] if s["session_id"] == "S005"][0]
    assert s005_after["start"] == "2026-12-29T16:30:00+05:30"
    assert _read_log() == []


def test_reschedule_enforces_12h_notice_and_state_rules(client):
    # S007 is 1.5h after now (11:30 IST vs 10:00 IST) -> less than 12h notice.
    r_soon = call_tool(
        client,
        "reschedule_session",
        "P008",
        "parent",
        {"session_id": "S007", "new_datetime": "2026-12-28T17:00:00+05:30"},
    )
    assert r_soon.status_code == 400
    assert r_soon.json()["error"]["code"] == "invalid_request"

    # Target time less than 12h from now.
    r_target_soon = call_tool(
        client,
        "reschedule_session",
        "P001",
        "parent",
        {"session_id": "S001", "new_datetime": "2026-12-21T16:00:00+05:30"},
    )
    assert r_target_soon.status_code == 400
    assert r_target_soon.json()["error"]["code"] == "invalid_request"

    # Target time in the past.
    r_past_target = call_tool(
        client,
        "reschedule_session",
        "P001",
        "parent",
        {"session_id": "S001", "new_datetime": "2026-12-18T17:00:00+05:30"},
    )
    assert r_past_target.status_code == 400

    # Moving to the exact same time is a no-op and refused.
    r_same = call_tool(
        client,
        "reschedule_session",
        "P001",
        "parent",
        {"session_id": "S001", "new_datetime": "2026-12-22T18:00:00+05:30"},
    )
    assert r_same.status_code == 400

    # S006 is past-start even though raw status says "scheduled".
    r_stale = call_tool(
        client,
        "reschedule_session",
        "P002",
        "parent",
        {"session_id": "S006", "new_datetime": "2026-12-28T17:00:00+05:30"},
    )
    assert r_stale.status_code == 400

    # S009 is cancelled.
    r_cancelled = call_tool(
        client,
        "reschedule_session",
        "P005",
        "parent",
        {"session_id": "S009", "new_datetime": "2026-12-28T17:00:00+05:30"},
    )
    assert r_cancelled.status_code == 400

    # ST013 is paused and has only completed sessions.
    r_paused = call_tool(
        client,
        "reschedule_session",
        "P013",
        "parent",
        {"session_id": "S061", "new_datetime": "2026-12-28T17:00:00+05:30"},
    )
    assert r_paused.status_code == 400

    assert _read_log() == []


def test_reschedule_missing_timezone_needs_clarification(client):
    r = call_tool(
        client,
        "reschedule_session",
        "P001",
        "parent",
        {"session_id": "S001", "new_datetime": "2026-12-28T17:00:00"},
    )
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "needs_clarification"

    r_date_only = call_tool(
        client,
        "reschedule_session",
        "P001",
        "parent",
        {"session_id": "S001", "new_datetime": "2026-12-28"},
    )
    assert r_date_only.status_code == 400
    assert r_date_only.json()["error"]["code"] == "needs_clarification"


def test_reschedule_blocks_winter_break_including_utc_boundary(client):
    for bad_dt in [
        "2026-12-30T17:00:00+05:30",
        "2027-01-01T10:00:00+05:30",
        "2027-01-03T18:00:00+05:30",
        "2026-12-29T20:00:00Z",      # 2026-12-30T01:30:00+05:30 in IST
        "2026-12-29T23:30:00+05:30", # spills past midnight into Dec 30
    ]:
        r = call_tool(
            client,
            "reschedule_session",
            "P001",
            "parent",
            {"session_id": "S001", "new_datetime": bad_dt},
        )
        assert r.status_code == 400
        assert r.json()["error"]["code"] == "invalid_request"

    # Moving S068 OUT of the winter break (2027-01-03 -> 2027-01-04) is allowed.
    r_ok = call_tool(
        client,
        "reschedule_session",
        "P015",
        "parent",
        {"session_id": "S068", "new_datetime": "2027-01-04T18:30:00+05:30"},
    )
    assert r_ok.status_code == 200


def test_reschedule_blocks_overlaps_without_leaking_other_student(client):
    # S001 (ST001, mentor M01) colliding with S002 (ST005, mentor M01, 2026-12-26 16:00-16:45).
    r_mentor = call_tool(
        client,
        "reschedule_session",
        "P001",
        "parent",
        {"session_id": "S001", "new_datetime": "2026-12-26T16:15:00+05:30"},
    )
    assert r_mentor.status_code == 400
    msg = r_mentor.json()["error"]["message"]
    assert "ST005" not in msg
    assert "Kabir" not in msg
    assert "S002" not in msg

    # Back-to-back right after S002 ends (16:45) is fine.
    r_b2b = call_tool(
        client,
        "reschedule_session",
        "P001",
        "parent",
        {"session_id": "S001", "new_datetime": "2026-12-26T16:45:00+05:30"},
    )
    assert r_b2b.status_code == 200

    # Student self-overlap: ST006 has S003 (Dec 23 17:00) and S004 (Dec 24 17:00).
    r_self = call_tool(
        client,
        "reschedule_session",
        "P004",
        "parent",
        {"session_id": "S003", "new_datetime": "2026-12-24T17:15:00+05:30"},
    )
    assert r_self.status_code == 400
    assert r_self.json()["error"]["code"] == "invalid_request"


def test_reschedule_monthly_limit_of_three(client):
    slots = [
        "2026-12-23T17:00:00+05:30",
        "2026-12-24T17:00:00+05:30",
        "2026-12-25T17:00:00+05:30",
        "2026-12-27T17:00:00+05:30",
    ]
    for dt in slots[:3]:
        r = call_tool(client, "reschedule_session", "P001", "parent", {"session_id": "S001", "new_datetime": dt})
        assert r.status_code == 200

    r4 = call_tool(client, "reschedule_session", "P001", "parent", {"session_id": "S001", "new_datetime": slots[3]})
    assert r4.status_code == 400
    assert r4.json()["error"]["code"] == "invalid_request"
    assert len(_read_log()) == 3


def test_escalate_and_feedback_actions(client):
    # Paused student's family can still escalate (e.g. ask to resume).
    r = call_tool(
        client,
        "escalate_to_coach",
        "P013",
        "parent",
        {"student_id": "ST013", "reason": "resume_request", "summary": "Ready to resume in January."},
    )
    assert r.status_code == 200
    assert r.json()["data"]["task"]["coach_id"] == "C03"
    assert r.json()["data"]["task"]["task_id"] == "T-0001"

    # Empty/whitespace summary or feedback is refused.
    r_bad = call_tool(
        client,
        "escalate_to_coach",
        "P001",
        "parent",
        {"student_id": "ST001", "reason": "other", "summary": "   "},
    )
    assert r_bad.status_code == 400

    r_fb_bad = call_tool(client, "log_feedback", "ST001", "teen", {"student_id": "ST001", "text": "   "})
    assert r_fb_bad.status_code == 400

    r_fb = call_tool(
        client,
        "log_feedback",
        "ST010",
        "teen",
        {"student_id": "ST010", "text": "Workshop pacing felt too fast."},
    )
    assert r_fb.status_code == 200
    assert r_fb.json()["data"]["feedback"]["feedback_id"] == "FB-0001"

    entries = _read_log()
    assert [e["action"] for e in entries] == ["escalate_to_coach", "log_feedback"]
