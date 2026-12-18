"""reschedule_session tool handler."""

from typing import Any

from app.auth import Role, authorize
from app.errors import ErrorCode, ToolError
from app.schemas import RescheduleSessionArgs, shape_session
from app.store import DataStore
from app.time_utils import parse_iso_datetime


def handle_reschedule_session(
    store: DataStore, caller_id: str, role: Role, args: RescheduleSessionArgs
) -> dict[str, Any]:
    """Reschedule an existing, non-cancelled session to a future ISO-8601 datetime."""
    session = store.sessions.get(args.session_id)
    if session is None:
        # Return forbidden rather than not_found to avoid leaking session existence.
        raise ToolError(
            ErrorCode.FORBIDDEN,
            "Caller is not authorized to access this session.",
        )

    authorize(store, caller_id, role, session["student_id"])

    if session.get("status") == "cancelled":
        raise ToolError(
            ErrorCode.INVALID_REQUEST,
            "Cannot reschedule a cancelled session.",
        )

    new_dt = parse_iso_datetime(args.new_datetime)
    if new_dt <= store.now:
        raise ToolError(
            ErrorCode.INVALID_REQUEST,
            "New session datetime must be in the future relative to current time.",
        )

    old_start = session["start"]
    new_start = args.new_datetime.strip()
    session["start"] = new_start

    store.append_action_log(
        tool="reschedule_session",
        caller_id=caller_id,
        role=role,
        args={"session_id": args.session_id, "new_datetime": new_start},
        result_summary={
            "session_id": args.session_id,
            "student_id": session["student_id"],
            "old_start": old_start,
            "new_start": new_start,
        },
    )
    return {"session": shape_session(session, role)}
