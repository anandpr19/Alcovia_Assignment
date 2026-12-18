"""list_sessions tool handler."""

from typing import Any

from app.auth import Role, authorize
from app.schemas import ListSessionsArgs, shape_session
from app.store import DataStore
from app.time_utils import is_session_upcoming, parse_iso_datetime


def handle_list_sessions(
    store: DataStore, caller_id: str, role: Role, args: ListSessionsArgs
) -> dict[str, Any]:
    """Return sessions for an authorized student, sorted earliest-first."""
    authorize(store, caller_id, role, args.student_id)
    sessions = list(store.sessions_by_student.get(args.student_id, []))

    if args.status == "upcoming":
        sessions = [s for s in sessions if is_session_upcoming(s, store.now)]
    elif args.status == "past":
        sessions = [s for s in sessions if not is_session_upcoming(s, store.now)]

    sessions.sort(key=lambda s: parse_iso_datetime(s["start"]))
    return {"sessions": [shape_session(s, role) for s in sessions]}
