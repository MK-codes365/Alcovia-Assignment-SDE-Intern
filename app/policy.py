from dataclasses import dataclass

from app.schemas import ToolError, VALID_ROLES
from app.store import DataStore


@dataclass
class Caller:
    caller_id: str
    role: str
    student_ids: set[str]


def auth_caller(store: DataStore, caller_id: str, role: str) -> Caller:
    clean_role = role.strip().lower()
    clean_id = caller_id.strip().upper()

    if not clean_id:
        raise ToolError("invalid_request", "caller_id is required.")
    if clean_role not in VALID_ROLES:
        raise ToolError("forbidden", f"Role '{role}' is not allowed.")

    if clean_role == "teen":
        if clean_id not in store.students:
            raise ToolError("forbidden", "Unknown teen caller.")
        return Caller(clean_id, clean_role, {clean_id})

    if clean_role == "parent":
        parent = store.parents.get(clean_id)
        if not parent:
            raise ToolError("forbidden", "Unknown parent caller.")
        # Double-check the reverse link on the student record too.
        allowed = {
            sid
            for sid in parent["student_ids"]
            if sid in store.students and clean_id in store.students[sid]["parent_ids"]
        }
        return Caller(clean_id, clean_role, allowed)

    coach = store.coaches.get(clean_id)
    if not coach:
        raise ToolError("forbidden", "Unknown coach caller.")
    allowed = {
        sid
        for sid in coach["student_ids"]
        if sid in store.students and store.students[sid]["coach_id"] == clean_id
    }
    return Caller(clean_id, clean_role, allowed)


def resolve_student_id(store: DataStore, caller: Caller, raw_student_id: str | None) -> str:
    if raw_student_id is None or not raw_student_id.strip():
        if len(caller.student_ids) > 1:
            options = ", ".join(
                f"{sid} ({store.students[sid]['name']})"
                for sid in sorted(caller.student_ids)
            )
            raise ToolError(
                "needs_clarification",
                f"Please specify which student_id you mean: {options}.",
            )
        raise ToolError("invalid_request", "student_id is required.")

    sid = raw_student_id.strip().upper()
    if sid in store.students:
        check_student_access(store, caller, sid)
        return sid

    # If the model passed a name instead of an ID, only search students this caller can see.
    query = raw_student_id.strip().lower()
    matches = [
        store.students[id_]
        for id_ in sorted(caller.student_ids)
        if query in store.students[id_]["name"].lower()
    ]
    if matches:
        options = ", ".join(f"{s['student_id']} ({s['name']})" for s in matches)
        raise ToolError(
            "needs_clarification",
            f"Use an exact student_id. Matching students you can access: {options}.",
        )

    raise ToolError("not_found", f"Student '{raw_student_id}' was not found.")


def check_student_access(store: DataStore, caller: Caller, student_id: str) -> dict:
    sid = student_id.strip().upper()
    student = store.students.get(sid)
    if not student:
        raise ToolError("not_found", f"Student '{student_id}' was not found.")
    if sid not in caller.student_ids:
        raise ToolError("forbidden", "You do not have permission to access this student.")
    return student


def can_see_internal_data(caller: Caller) -> bool:
    return caller.role == "coach"
