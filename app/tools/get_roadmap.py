"""get_roadmap tool handler."""

from typing import Any

from app.auth import Role, authorize
from app.errors import ErrorCode, ToolError
from app.schemas import GetRoadmapArgs
from app.store import DataStore


def handle_get_roadmap(
    store: DataStore, caller_id: str, role: Role, args: GetRoadmapArgs
) -> dict[str, Any]:
    """Return the personal roadmap for an authorized student, or not_found if none exists."""
    authorize(store, caller_id, role, args.student_id)
    roadmap = store.roadmaps_by_student.get(args.student_id)
    if roadmap is None:
        raise ToolError(
            ErrorCode.NOT_FOUND,
            f"No roadmap has been created yet for student {args.student_id}.",
        )
    return roadmap
