import json
import re
import threading
from datetime import date, datetime, timedelta, timezone
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
ACTIONS_LOG = BASE_DIR / "actions_log.jsonl"

IST = timezone(timedelta(hours=5, minutes=30))
# Winter break from FAQ F016: no sessions from 30 Dec to 3 Jan (inclusive, IST).
BREAK_START = date(2026, 12, 30)
BREAK_END = date(2027, 1, 3)


def _read_json(path: Path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def clean_name(raw: str) -> str:
    name = " ".join(raw.strip().split())
    # ST011 is stored as " aarav khanna" - fix all-lowercase names without messing up D'Souza.
    if name == name.lower():
        return name.title()
    return name


def parse_dt(raw: str) -> datetime:
    text = raw.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    return datetime.fromisoformat(text)


def parse_log_date(raw: str) -> date:
    text = raw.strip()
    # Some entries (L006, L023, L042) use DD/MM/YYYY instead of YYYY-MM-DD.
    if "/" in text:
        return datetime.strptime(text, "%d/%m/%Y").date()
    return date.fromisoformat(text)


def _norm_question(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9\s]", "", text.lower())
    return " ".join(cleaned.split())


class DataStore:
    def __init__(self, data_dir: Path = DATA_DIR, log_path: Path = ACTIONS_LOG):
        self.data_dir = data_dir
        self.log_path = log_path
        self.lock = threading.Lock()
        self.reset(clear_log=False)

    def reset(self, clear_log: bool = True) -> None:
        with self.lock:
            meta = _read_json(self.data_dir / "meta.json")
            self.now = parse_dt(meta["now"]).astimezone(IST)

            self.students: dict[str, dict] = {}
            for s in _read_json(self.data_dir / "students.json"):
                sid = s["student_id"].strip().upper()
                self.students[sid] = {
                    **s,
                    "student_id": sid,
                    "name": clean_name(s["name"]),
                    "coach_id": s["coach_id"].strip().upper(),
                    "parent_ids": [pid.strip().upper() for pid in s["parent_ids"]],
                }

            self.parents: dict[str, dict] = {}
            for p in _read_json(self.data_dir / "parents.json"):
                pid = p["parent_id"].strip().upper()
                self.parents[pid] = {
                    **p,
                    "parent_id": pid,
                    "student_ids": [sid.strip().upper() for sid in p["student_ids"]],
                }

            self.coaches: dict[str, dict] = {}
            for c in _read_json(self.data_dir / "coaches.json"):
                cid = c["coach_id"].strip().upper()
                self.coaches[cid] = {
                    **c,
                    "coach_id": cid,
                    "student_ids": [sid.strip().upper() for sid in c["student_ids"]],
                }

            self.roadmaps: dict[str, dict] = {}
            for r in _read_json(self.data_dir / "roadmaps.json"):
                sid = r["student_id"].strip().upper()
                self.roadmaps[sid] = {**r, "student_id": sid}

            # S057 shows up twice identically in sessions.json, so keep the first copy.
            self.sessions: dict[str, dict] = {}
            for s in _read_json(self.data_dir / "sessions.json"):
                sess_id = s["session_id"].strip().upper()
                if sess_id in self.sessions:
                    continue
                start_dt = parse_dt(s["start"]).astimezone(IST)
                self.sessions[sess_id] = {
                    "session_id": sess_id,
                    "student_id": s["student_id"].strip().upper(),
                    "mentor_id": s["mentor_id"].strip().upper(),
                    "mentor_name": s["mentor_name"].strip(),
                    "type": s["type"],
                    "start_dt": start_dt,
                    "start": start_dt.isoformat(),
                    "duration_min": s["duration_min"],
                    "status": s["status"],
                    "summary_for_family": (s.get("summary_for_family") or "").strip() or None,
                    "internal_note": (s.get("internal_note") or "").strip() or None,
                }

            self.logs: list[dict] = []
            for entry in _read_json(self.data_dir / "progress_logs.json"):
                # L010 has lowercase "st003" and some dates are DD/MM/YYYY.
                iso_date = parse_log_date(entry["date"]).isoformat()
                self.logs.append(
                    {
                        "log_id": entry["log_id"].strip().upper(),
                        "student_id": entry["student_id"].strip().upper(),
                        "date": iso_date,
                        "text": entry["text"].strip(),
                        "logged_by": entry["logged_by"].strip().upper(),
                    }
                )

            # Duplicate FAQ questions exist (F002/F017 and F003/F018); keep the newest updated_at.
            latest_faqs: dict[str, dict] = {}
            for faq in _read_json(self.data_dir / "faqs.json"):
                key = _norm_question(faq["question"])
                prev = latest_faqs.get(key)
                if prev is None or faq["updated_at"] > prev["updated_at"]:
                    latest_faqs[key] = faq
            self.faqs: list[dict] = list(latest_faqs.values())

            self.task_count = 0
            self.feedback_count = 0
            self.reschedules_by_student_month: dict[tuple[str, str], int] = {}

            if clear_log:
                self.log_path.write_text("", encoding="utf-8")

    def append_action(self, record: dict) -> None:
        entry = {
            "timestamp": self.now.isoformat(),
            **record,
        }
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def next_task_id(self) -> str:
        self.task_count += 1
        return f"T-{self.task_count:04d}"

    def next_feedback_id(self) -> str:
        self.feedback_count += 1
        return f"FB-{self.feedback_count:04d}"

    def reschedule_count(self, student_id: str, month: str) -> int:
        return self.reschedules_by_student_month.get((student_id, month), 0)

    def add_reschedule(self, student_id: str, month: str) -> None:
        key = (student_id, month)
        self.reschedules_by_student_month[key] = self.reschedules_by_student_month.get(key, 0) + 1


store = DataStore()
