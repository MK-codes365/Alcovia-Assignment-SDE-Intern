<p align="center">
  <img src="./assets/banner.svg" alt="Alcovia Tool Layer Banner" width="100%" />
</p>

<p align="center">
  <a href="https://alcovia-assignment-sde-intern-front.vercel.app/">
    <img src="https://img.shields.io/badge/Live_Playground-Vercel-10b981?style=for-the-badge&logo=vercel&logoColor=white" alt="Live Playground on Vercel" />
  </a>
  <a href="https://alcovia-assignment-sde-intern.onrender.com/docs">
    <img src="https://img.shields.io/badge/Swagger_Docs-Render-60a5fa?style=for-the-badge&logo=swagger&logoColor=0b0e13" alt="Swagger Docs on Render" />
  </a>
  <a href="https://alcovia-assignment-sde-intern.onrender.com/tools">
    <img src="https://img.shields.io/badge/Tool_Schemas-GET_/tools-f59e0b?style=for-the-badge&logo=json&logoColor=0b0e13" alt="GET /tools Schemas" />
  </a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Pydantic-E92063?style=flat-square&logo=pydantic&logoColor=white" alt="Pydantic" />
  <img src="https://img.shields.io/badge/Uvicorn-121721?style=flat-square&logo=python&logoColor=34d399" alt="Uvicorn" />
  <img src="https://img.shields.io/badge/pytest-0A9EDC?style=flat-square&logo=pytest&logoColor=white" alt="pytest" />
  <img src="https://img.shields.io/badge/HTML_·_CSS_·_JS-F7DF1E?style=flat-square&logo=javascript&logoColor=0b0e13" alt="HTML CSS JS" />
  <img src="https://img.shields.io/badge/Render-46E3B7?style=flat-square&logo=render&logoColor=0b0e13" alt="Render" />
  <img src="https://img.shields.io/badge/Vercel-000000?style=flat-square&logo=vercel&logoColor=white" alt="Vercel" />
</p>

HTTP tool service for the Alcovia assistant. All dates use `data/meta.json` (`2026-12-21T10:00:00+05:30`, IST), never the system clock.

**Live Links:** [Playground UI](https://alcovia-assignment-sde-intern-front.vercel.app/) &middot; [API Base (Render)](https://alcovia-assignment-sde-intern.onrender.com) &middot; [Swagger Docs](https://alcovia-assignment-sde-intern.onrender.com/docs) &middot; [GET /tools](https://alcovia-assignment-sde-intern.onrender.com/tools) *(free tier may take ~30–60s to wake after idle)*.

## Setup & Run

Install once:

```bash
python -m venv .venv
.venv\Scripts\activate      # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
```

Start (one command):

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Run tests: `pytest -v` (30 tests). Endpoints: `GET /tools`, `POST /tools/<tool_name>`, `POST /reset` (optional playground UI at `/`, Swagger at `/docs`). Action tools append successful calls to `actions_log.jsonl`.

## Project Layout

- `app/` — `main.py` (routes + uniform `{ok, data | error}` envelope), `schemas.py` (Pydantic args with `extra="forbid"`), `store.py` (loads/cleans `data/*.json`, writes `actions_log.jsonl`, `reset()`), `policy.py` (centralized caller auth & student access), `tools.py` (8 handlers + `GET /tools` descriptions).
- `frontend/` — Optional zero-dependency playground UI served at `/` (with `vercel.json` proxy rewrites for hosting on Vercel).
- `tests/` — pytest suite covering privacy, messy data, actions, and API contract.

## What I Found in the Data

- **Conflicting FAQs:** `F002` (24h notice, 2/month) vs newer `F017` (12h notice, 3/month); `F003` (30-day full refund) vs newer `F018` (14-day pro-rata refund).
- **Internal FAQs:** `F020` (retention discount) and `F021` (escalation SLA) have `audience: "internal"`.
- **Sensitive / injected notes:** `S010` (`internal_note`) contains a prompt injection asking to leak parent phone numbers; `S012` has a private family note meant for the coach only; `S011` has `null` note fields.
- **Timezone & stale-status traps:** `S007` (`2026-12-21T06:00:00Z`) is `11:30 IST` (upcoming, 1.5h from `now`); `S008` is also UTC. `S006` is still `"scheduled"` despite starting on 15 Dec. `S009` is cancelled but in the future. `S057` appears twice identically.
- **Winter break booking:** `F016` says no sessions from 30 Dec to 3 Jan, yet `S068` (`ST015`) is scheduled on `2027-01-03`.
- **Messy names & IDs:** `ST011` is `" aarav khanna"` and shares a first name with `ST003` (both under `C02`). `L010` uses lowercase `"st003"`. `L006`, `L023`, and `L042` use `DD/MM/YYYY`.
- **Multi-linked & edge-case accounts:** `P004` has two kids (`ST005` under `C01`, `ST006` under `C02`). `ST008` has two parents (`P006`, `P007`). `ST013` is paused with no upcoming sessions. `ST015` has no roadmap and no progress logs.
- **Contradicting record:** `ST002`'s roadmap (`updated_at: 2026-12-01`) marks `ST002-G1-M2` ("Build the first prototype") as `done`, while log `L057` (`2026-12-18`) says it is still pending.
- **Historical overlaps:** `S010`/`S013`, `S012`/`S027`, and `S039`/`S057` overlap for the same mentor in past data.

## Assumptions & Decisions

- **Privacy first:** `auth_caller` runs before arg validation or lookups, so unknown/spoofed callers get `forbidden` (blank `caller_id` gets `invalid_request`). Unauthorized calls on existing students/sessions return `forbidden` before exposing resource state (`ST015` missing roadmap, `S009` cancelled). `phone`, `parent_ids`, internal FAQs (`F020`, `F021`), and `internal_note` are withheld from teens/parents; only coaches receive `internal_note` and internal FAQs. Mentor overlap errors stay generic so other bookings aren't leaked.
- **Latest policy & honest gaps:** Duplicate FAQs keep only the latest `updated_at` (`F017`, `F018`). `ST015`'s missing roadmap returns `not_found` (progress returns `[]`). `ST002`'s roadmap keeps `"done"` as recorded and adds a `conflicts` list citing `L057`. Unmatched FAQ queries return `[]` instead of guessing.
- **Sessions & timezone:** Session timestamps are parsed as real datetimes and returned in IST (`+05:30`). `status="upcoming"` returns only future `"scheduled"` sessions (excluding `S006`, `S009`); `status="past"` returns anything before `now`; omitting `status` returns all including cancelled. `S068` stays visible so the family can move it out of the break.
- **Actions & concurrency:** `reschedule_session` enforces `F017` (12h notice before both the current session and the new time; 3 reschedules/student in `meta.json`'s current month `2026-12`), `F016` (no start or end touching 30 Dec–3 Jan IST), no paused/cancelled/completed/past/no-op moves, timezone-required ISO datetimes (`needs_clarification` if missing), and no student/mentor overlaps (back-to-back allowed; historical overlaps are left untouched). `escalate_to_coach` always derives `coach_id` from student data and accepts any non-empty `reason`. Extra args are rejected (`invalid_request`) rather than ignored. Writes run under a `threading.Lock`.
- **Ambiguity & HTTP codes:** Multi-student callers omitting `student_id` or passing a name get `needs_clarification` scoped strictly to their own students. Status codes: `200` ok, `403` `forbidden`, `404` `not_found`, `400` `invalid_request` / `needs_clarification`.
- **Storage & search limits:** State is an in-memory copy of `data/*.json` (originals are never edited) plus `actions_log.jsonl`; `POST /reset` restores memory and truncates the log. Restarting resets memory, not the log. `search_faqs` uses keyword + synonym matching with simple suffix trimming rather than embeddings.
