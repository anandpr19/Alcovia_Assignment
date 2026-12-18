"""log_feedback tool handler."""

from typing import Any

from app.auth import Role, authorize
from app.errors import ErrorCode, ToolError
from app.schemas import LogFeedbackArgs
from app.store import DataStore


def handle_log_feedback(
    store: DataStore, caller_id: str, role: Role, args: LogFeedbackArgs
) -> dict[str, Any]:
    """Record feedback for an authorized student and append to the action log."""
    authorize(store, caller_id, role, args.student_id)
    cleaned_text = args.text.strip()
    if not cleaned_text:
        raise ToolError(ErrorCode.INVALID_REQUEST, "Feedback text must not be empty.")

    feedback_id = store.next_feedback_id()
    result_feedback = {
        "feedback_id": feedback_id,
        "student_id": args.student_id,
    }
    store.append_action_log(
        tool="log_feedback",
        caller_id=caller_id,
        role=role,
        args={"student_id": args.student_id, "text": cleaned_text},
        result_summary=result_feedback,
    )
    return {"feedback": result_feedback}
