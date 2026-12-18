"""get_progress tool handler."""

from typing import Any

from app.auth import Role, authorize
from app.errors import ErrorCode, ToolError
from app.schemas import GetProgressArgs, shape_progress
from app.store import DataStore
from app.time_utils import parse_flexible_date


def handle_get_progress(
    store: DataStore, caller_id: str, role: Role, args: GetProgressArgs
) -> dict[str, Any]:
    """Return chronological progress log entries for an authorized student."""
    authorize(store, caller_id, role, args.student_id)

    from_dt = parse_flexible_date(args.from_date) if args.from_date is not None else None
    to_dt = parse_flexible_date(args.to_date) if args.to_date is not None else None

    if from_dt is not None and to_dt is not None and from_dt > to_dt:
        raise ToolError(
            ErrorCode.INVALID_REQUEST,
            "'from' date must not be after 'to' date.",
        )

    entries = store.logs_by_student.get(args.student_id, [])
    filtered: list[tuple[Any, dict[str, Any]]] = []
    for entry in entries:
        entry_date = parse_flexible_date(entry["date"])
        if from_dt is not None and entry_date < from_dt:
            continue
        if to_dt is not None and entry_date > to_dt:
            continue
        filtered.append((entry_date, entry))

    filtered.sort(key=lambda pair: (pair[0], pair[1]["log_id"]))
    return {"entries": [shape_progress(entry) for _, entry in filtered]}
