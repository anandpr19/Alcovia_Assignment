"""list_students tool handler."""

from typing import Any

from app.auth import Role, resolve_caller_students
from app.schemas import ListStudentsArgs, shape_student
from app.store import DataStore


def handle_list_students(
    store: DataStore, caller_id: str, role: Role, args: ListStudentsArgs
) -> dict[str, Any]:
    """Return all students in the caller's scope, optionally filtered by name."""
    students = resolve_caller_students(store, caller_id, role)
    if args.name is not None:
        query = args.name.strip().casefold()
        if query:
            students = [
                s for s in students if query in s["name"].strip().casefold()
            ]
    return {"students": [shape_student(s) for s in students]}
