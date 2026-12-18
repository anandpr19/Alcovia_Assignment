"""Single authorization module through which every tool funnels."""

from typing import Any, Literal

from app.errors import ErrorCode, ToolError
from app.store import DataStore

Role = Literal["teen", "parent", "coach"]


def resolve_caller_students(
    store: DataStore, caller_id: str, role: Role
) -> list[dict[str, Any]]:
    """Validate caller_id/role and return all Student records within caller's scope."""
    if role == "teen":
        student = store.students.get(caller_id)
        if student is None:
            raise ToolError(ErrorCode.FORBIDDEN, "Caller is not authorized.")
        return [student]

    if role == "parent":
        parent = store.parents.get(caller_id)
        if parent is None:
            raise ToolError(ErrorCode.FORBIDDEN, "Caller is not authorized.")
        return [store.students[sid] for sid in parent["student_ids"]]

    if role == "coach":
        coach = store.coaches.get(caller_id)
        if coach is None:
            raise ToolError(ErrorCode.FORBIDDEN, "Caller is not authorized.")
        return [store.students[sid] for sid in coach["student_ids"]]

    raise ToolError(ErrorCode.FORBIDDEN, "Caller is not authorized.")


def authorize(
    store: DataStore, caller_id: str, role: Role, student_id: str
) -> dict[str, Any]:
    """Return the Student record if caller may act for them, else raise ToolError(forbidden).

    This is the ONLY place student-level access is decided. Unauthorized and
    nonexistent student_id values both return 'forbidden' to avoid leaking ID existence.
    """
    allowed_students = resolve_caller_students(store, caller_id, role)
    for student in allowed_students:
        if student["student_id"] == student_id:
            return student
    raise ToolError(
        ErrorCode.FORBIDDEN,
        "Caller is not authorized to access this student.",
    )
