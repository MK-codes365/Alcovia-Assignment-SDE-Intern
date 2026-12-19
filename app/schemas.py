from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


VALID_ROLES = ("teen", "parent", "coach")
ErrorCode = Literal["forbidden", "not_found", "invalid_request", "needs_clarification"]


class ToolError(Exception):
    # Raised by policy/tool checks and turned into the standard {ok: false} JSON response.
    def __init__(self, code: ErrorCode, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


class ToolRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    caller_id: str = Field(..., min_length=1)
    role: str = Field(..., min_length=1)
    args: dict[str, Any] = Field(default_factory=dict)


class StrictArgs(BaseModel):
    # Reject unknown args so a model can't sneak in extra flags like override_privacy=true.
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class ListStudentsArgs(StrictArgs):
    name: str | None = Field(
        default=None,
        description="Optional full or partial student name to filter by (case-insensitive).",
    )


class GetRoadmapArgs(StrictArgs):
    student_id: str | None = Field(
        default=None,
        description="Student ID like ST001. Call list_students first if you only have a name.",
    )


class ListSessionsArgs(StrictArgs):
    student_id: str | None = Field(
        default=None,
        description="Student ID like ST001. Call list_students first if you only have a name.",
    )
    status: Literal["upcoming", "past"] | None = Field(
        default=None,
        description="Filter by 'upcoming' (scheduled, at or after now), 'past' (before now), or omit for all including cancelled.",
    )


class GetProgressArgs(StrictArgs):
    student_id: str | None = Field(
        default=None,
        description="Student ID like ST001. Call list_students first if you only have a name.",
    )
    from_date: str | None = Field(
        default=None,
        alias="from",
        description="Inclusive start date in YYYY-MM-DD format.",
    )
    to_date: str | None = Field(
        default=None,
        alias="to",
        description="Inclusive end date in YYYY-MM-DD format.",
    )


class SearchFaqsArgs(StrictArgs):
    query: str = Field(
        ...,
        min_length=1,
        description="User's question or keywords to search in the Alcovia FAQ.",
    )


class RescheduleSessionArgs(StrictArgs):
    session_id: str = Field(
        ...,
        min_length=1,
        description="Session ID like S005 from list_sessions.",
    )
    new_datetime: str = Field(
        ...,
        min_length=1,
        description="New start time as ISO-8601 with timezone offset, e.g. 2026-12-28T17:30:00+05:30.",
    )


class EscalateToCoachArgs(StrictArgs):
    student_id: str | None = Field(
        default=None,
        description="Student ID like ST001.",
    )
    reason: str = Field(
        ...,
        min_length=1,
        max_length=80,
        description="Short category like mentor_change, pause_request, missed_sessions, billing, concern, or other.",
    )
    summary: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="Clear summary of what happened and what the coach should do.",
    )


class LogFeedbackArgs(StrictArgs):
    student_id: str | None = Field(
        default=None,
        description="Student ID like ST001.",
    )
    text: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="Feedback or complaint text to record.",
    )
