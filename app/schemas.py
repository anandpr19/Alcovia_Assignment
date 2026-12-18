"""Pydantic request schemas (used for both validation and GET /tools) and role-based response shapers."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.auth import Role
from app.time_utils import parse_flexible_date


class ToolCallEnvelope(BaseModel):
    """Standard request envelope for POST /tools/{tool_name}."""

    caller_id: str = Field(
        ...,
        min_length=1,
        description="ID of the calling user (e.g. 'ST001' for teen, 'P001' for parent, 'C01' for coach).",
    )
    role: Role = Field(
        ...,
        description="Role of the caller: 'teen', 'parent', or 'coach'.",
    )
    args: dict[str, Any] = Field(
        default_factory=dict,
        description="Tool-specific arguments object.",
    )


class BaseToolArgs(BaseModel):
    """Base class for tool argument models; ignores unexpected extra keys gracefully."""

    model_config = ConfigDict(extra="ignore")


class ListStudentsArgs(BaseToolArgs):
    name: str | None = Field(
        default=None,
        description="Optional student name substring filter (case-insensitive, whitespace-trimmed). Omit to return all students in caller's scope.",
    )


class GetRoadmapArgs(BaseToolArgs):
    student_id: str = Field(
        ...,
        min_length=1,
        description="Target student's ID (e.g. 'ST001'), as returned by list_students.",
    )


class ListSessionsArgs(BaseToolArgs):
    student_id: str = Field(
        ...,
        min_length=1,
        description="Target student's ID (e.g. 'ST001'), as returned by list_students.",
    )
    status: Literal["upcoming", "past"] | None = Field(
        default=None,
        description="Optional filter: 'upcoming' or 'past' (classified by session start vs current time, excluding cancelled sessions from upcoming). Omit to return all sessions sorted earliest-first.",
    )


class GetProgressArgs(BaseToolArgs):
    student_id: str = Field(
        ...,
        min_length=1,
        description="Target student's ID (e.g. 'ST012'), as returned by list_students.",
    )
    from_date: str | None = Field(
        default=None,
        alias="from",
        description="Optional inclusive start date in YYYY-MM-DD format (e.g. '2026-11-01'). Omit for no lower date bound.",
    )
    to_date: str | None = Field(
        default=None,
        alias="to",
        description="Optional inclusive end date in YYYY-MM-DD format (e.g. '2026-12-21'). Omit for no upper date bound.",
    )


class SearchFaqsArgs(BaseToolArgs):
    query: str = Field(
        ...,
        description="Natural-language search query or keywords (e.g. 'how long is a mentor session').",
    )


class RescheduleSessionArgs(BaseToolArgs):
    session_id: str = Field(
        ...,
        min_length=1,
        description="ID of the session to reschedule (e.g. 'S005'), as returned by list_sessions.",
    )
    new_datetime: str = Field(
        ...,
        min_length=1,
        description="New session start time as an ISO-8601 datetime with timezone offset, in the future relative to current time (e.g. '2026-12-28T17:30:00+05:30').",
    )


class EscalateToCoachArgs(BaseToolArgs):
    student_id: str = Field(
        ...,
        min_length=1,
        description="Target student's ID (e.g. 'ST009'), as returned by list_students.",
    )
    reason: str = Field(
        ...,
        min_length=1,
        description="Short category or reason for escalation (e.g. 'mentor_change', 'schedule_conflict').",
    )
    summary: str = Field(
        ...,
        min_length=1,
        description="Detailed context for the student's assigned coach explaining the issue and any preferences.",
    )


class LogFeedbackArgs(BaseToolArgs):
    student_id: str = Field(
        ...,
        min_length=1,
        description="Target student's ID (e.g. 'ST010'), as returned by list_students.",
    )
    text: str = Field(
        ...,
        min_length=1,
        description="Non-empty feedback text about a session, workshop, or program experience.",
    )


# --- Per-role allowlist response shapers ---


def shape_student(student: dict[str, Any]) -> dict[str, Any]:
    """Allowlist public/scoped student fields (strips phone, parent_ids, joined_on)."""
    return {
        "student_id": student["student_id"],
        "name": student["name"],
        "grade": student["grade"],
        "coach_id": student["coach_id"],
        "status": student["status"],
    }


def shape_session(session: dict[str, Any], role: Role) -> dict[str, Any]:
    """Allowlist session fields; internal_note is exposed ONLY to coach."""
    shaped: dict[str, Any] = {
        "session_id": session["session_id"],
        "student_id": session["student_id"],
        "type": session["type"],
        "mentor_name": session["mentor_name"],
        "start": session["start"],
        "duration_min": session["duration_min"],
        "status": session["status"],
        "summary": session.get("summary_for_family") or None,
    }
    if role == "coach":
        shaped["internal_note"] = session.get("internal_note") or None
    return shaped


def shape_progress(entry: dict[str, Any]) -> dict[str, Any]:
    """Allowlist progress log fields (strips logged_by for all roles)."""
    return {
        "log_id": entry["log_id"],
        "student_id": entry["student_id"],
        "date": parse_flexible_date(entry["date"]).isoformat(),
        "text": entry["text"],
    }


def shape_faq(faq: dict[str, Any]) -> dict[str, Any]:
    """Allowlist FAQ fields (strips category and audience)."""
    return {
        "faq_id": faq["faq_id"],
        "question": faq["question"],
        "answer": faq["answer"],
        "updated_at": faq["updated_at"],
    }
