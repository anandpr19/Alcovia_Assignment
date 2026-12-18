"""Tool registry mapping each of the 8 tool names to its handler, Pydantic schema, and description."""

from dataclasses import dataclass
from typing import Any, Callable

from pydantic import BaseModel

from app.auth import Role
from app.schemas import (
    EscalateToCoachArgs,
    GetProgressArgs,
    GetRoadmapArgs,
    ListSessionsArgs,
    ListStudentsArgs,
    LogFeedbackArgs,
    RescheduleSessionArgs,
    SearchFaqsArgs,
)
from app.store import DataStore
from app.tools.escalate_to_coach import handle_escalate_to_coach
from app.tools.get_progress import handle_get_progress
from app.tools.get_roadmap import handle_get_roadmap
from app.tools.list_sessions import handle_list_sessions
from app.tools.list_students import handle_list_students
from app.tools.log_feedback import handle_log_feedback
from app.tools.reschedule_session import handle_reschedule_session
from app.tools.search_faqs import handle_search_faqs


@dataclass(frozen=True)
class ToolSpec:
    """Metadata and handler for a single registered tool."""

    name: str
    description: str
    args_model: type[BaseModel]
    handler: Callable[[DataStore, str, Role, Any], dict[str, Any]]


TOOL_REGISTRY: dict[str, ToolSpec] = {
    "list_students": ToolSpec(
        name="list_students",
        description=(
            "List students within the caller's authorized scope (teen: self only; parent: linked children; "
            "coach: assigned students). Optionally filter by a case-insensitive, whitespace-trimmed name "
            "substring. Returns an empty list (ok: true) if no students match the name filter."
        ),
        args_model=ListStudentsArgs,
        handler=handle_list_students,
    ),
    "get_roadmap": ToolSpec(
        name="get_roadmap",
        description=(
            "Fetch a student's personal goal and milestone roadmap. Callable by the teen, their linked "
            "parent(s), or their assigned coach. Returns 'forbidden' if the caller is not authorized for "
            "student_id (or if student_id does not exist), and 'not_found' if the student is authorized "
            "but has no roadmap yet."
        ),
        args_model=GetRoadmapArgs,
        handler=handle_get_roadmap,
    ),
    "list_sessions": ToolSpec(
        name="list_sessions",
        description=(
            "List mentor and coach sessions for an authorized student, sorted earliest-first by start time. "
            "Callable by teen, linked parent(s), or assigned coach. If 'status' is omitted, all sessions "
            "(past, upcoming, and cancelled) are returned. 'upcoming' vs 'past' is classified by comparing "
            "start time against current time, with cancelled sessions excluded from 'upcoming'. "
            "Coaches also receive 'internal_note'; teens and parents never do."
        ),
        args_model=ListSessionsArgs,
        handler=handle_list_sessions,
    ),
    "get_progress": ToolSpec(
        name="get_progress",
        description=(
            "Fetch chronological progress log entries for an authorized student, sorted earliest-first by date. "
            "Callable by teen, linked parent(s), or assigned coach. 'from' and 'to' are inclusive YYYY-MM-DD "
            "date bounds; omitting either leaves that bound open-ended. Returns 'invalid_request' if from > to."
        ),
        args_model=GetProgressArgs,
        handler=handle_get_progress,
    ),
    "search_faqs": ToolSpec(
        name="search_faqs",
        description=(
            "Search Alcovia program FAQs by natural-language query or keywords. Callable by any valid teen, "
            "parent, or coach. Internal-only FAQs are automatically excluded for teen and parent callers. "
            "When multiple FAQs cover the same topic, the most recently updated entry ranks first. Returns an "
            "empty results list (ok: true) if nothing matches."
        ),
        args_model=SearchFaqsArgs,
        handler=handle_search_faqs,
    ),
    "reschedule_session": ToolSpec(
        name="reschedule_session",
        description=(
            "Reschedule an existing session to a new future ISO-8601 datetime. Callable by the session's "
            "student, their linked parent(s), or their assigned coach. Returns 'forbidden' if the caller is "
            "not authorized for this session's student or if the session does not exist. Returns "
            "'invalid_request' if the session is cancelled, new_datetime is invalid, or new_datetime is not "
            "in the future."
        ),
        args_model=RescheduleSessionArgs,
        handler=handle_reschedule_session,
    ),
    "escalate_to_coach": ToolSpec(
        name="escalate_to_coach",
        description=(
            "Create an escalation task routed to the student's assigned coach (derived server-side). "
            "Callable by the teen, their linked parent(s), or their assigned coach. Both 'reason' and "
            "'summary' must be non-empty. Returns 'forbidden' if caller is not authorized for student_id."
        ),
        args_model=EscalateToCoachArgs,
        handler=handle_escalate_to_coach,
    ),
    "log_feedback": ToolSpec(
        name="log_feedback",
        description=(
            "Log feedback about a session, workshop, or program experience for an authorized student. "
            "Callable by the teen, their linked parent(s), or their assigned coach. 'text' must be non-empty."
        ),
        args_model=LogFeedbackArgs,
        handler=handle_log_feedback,
    ),
}
