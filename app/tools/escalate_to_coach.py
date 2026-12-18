"""escalate_to_coach tool handler."""

from typing import Any

from app.auth import Role, authorize
from app.errors import ErrorCode, ToolError
from app.schemas import EscalateToCoachArgs
from app.store import DataStore


def handle_escalate_to_coach(
    store: DataStore, caller_id: str, role: Role, args: EscalateToCoachArgs
) -> dict[str, Any]:
    """Create a coach escalation task for an authorized student, deriving coach_id server-side."""
    student = authorize(store, caller_id, role, args.student_id)
    reason = args.reason.strip()
    summary = args.summary.strip()
    if not reason:
        raise ToolError(ErrorCode.INVALID_REQUEST, "Escalation reason must not be empty.")
    if not summary:
        raise ToolError(ErrorCode.INVALID_REQUEST, "Escalation summary must not be empty.")

    task_id = store.next_task_id()
    task = {
        "task_id": task_id,
        "student_id": args.student_id,
        "coach_id": student["coach_id"],
        "reason": reason,
    }
    store.append_action_log(
        tool="escalate_to_coach",
        caller_id=caller_id,
        role=role,
        args={"student_id": args.student_id, "reason": reason, "summary": summary},
        result_summary=task,
    )
    return {"task": task}
