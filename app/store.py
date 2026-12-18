"""In-memory data store, referential integrity checks, action log, and reset support."""

from collections import defaultdict
from datetime import datetime
import json
from pathlib import Path
from typing import Any

from app.time_utils import load_meta_now

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = BASE_DIR / "data"
DEFAULT_ACTION_LOG_PATH = BASE_DIR / "actions_log.jsonl"


class DataStore:
    """Single shared mutable in-memory store for all tools."""

    def __init__(
        self,
        data_dir: Path = DEFAULT_DATA_DIR,
        action_log_path: Path = DEFAULT_ACTION_LOG_PATH,
    ) -> None:
        self.data_dir = data_dir
        self.action_log_path = action_log_path
        self.now: datetime
        self.now_iso: str
        self.students: dict[str, dict[str, Any]] = {}
        self.parents: dict[str, dict[str, Any]] = {}
        self.coaches: dict[str, dict[str, Any]] = {}
        self.sessions: dict[str, dict[str, Any]] = {}
        self.sessions_by_student: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self.logs_by_student: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self.roadmaps_by_student: dict[str, dict[str, Any]] = {}
        self.faqs: list[dict[str, Any]] = []
        self.task_seq: int = 0
        self.feedback_seq: int = 0
        self.load()

    def _read_json(self, filename: str) -> Any:
        path = self.data_dir / filename
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)

    def load(self) -> None:
        """Load all JSON datasets from disk, build lookup indices, and verify integrity."""
        self.now, self.now_iso = load_meta_now(self.data_dir)

        students_raw = self._read_json("students.json")
        parents_raw = self._read_json("parents.json")
        coaches_raw = self._read_json("coaches.json")
        sessions_raw = self._read_json("sessions.json")
        roadmaps_raw = self._read_json("roadmaps.json")
        logs_raw = self._read_json("progress_logs.json")
        faqs_raw = self._read_json("faqs.json")

        self.students = {s["student_id"]: s for s in students_raw}
        self.parents = {p["parent_id"]: p for p in parents_raw}
        self.coaches = {c["coach_id"]: c for c in coaches_raw}
        self.sessions = {s["session_id"]: s for s in sessions_raw}

        self.sessions_by_student = defaultdict(list)
        for sess in sessions_raw:
            self.sessions_by_student[sess["student_id"]].append(sess)

        self.logs_by_student = defaultdict(list)
        for entry in logs_raw:
            self.logs_by_student[entry["student_id"]].append(entry)

        self.roadmaps_by_student = {r["student_id"]: r for r in roadmaps_raw}
        self.faqs = faqs_raw

        self.task_seq = 0
        self.feedback_seq = 0
        self._assert_referential_integrity()

    def _assert_referential_integrity(self) -> None:
        """Verify bidirectional student<->coach and student<->parent links on load."""
        for student_id, student in self.students.items():
            coach_id = student.get("coach_id")
            if coach_id not in self.coaches:
                raise ValueError(f"Student {student_id} references unknown coach {coach_id}.")
            if student_id not in self.coaches[coach_id].get("student_ids", []):
                raise ValueError(
                    f"Integrity mismatch: student {student_id} lists coach {coach_id}, "
                    f"but coach does not list {student_id}."
                )
            for parent_id in student.get("parent_ids", []):
                if parent_id not in self.parents:
                    raise ValueError(f"Student {student_id} references unknown parent {parent_id}.")
                if student_id not in self.parents[parent_id].get("student_ids", []):
                    raise ValueError(
                        f"Integrity mismatch: student {student_id} lists parent {parent_id}, "
                        f"but parent does not list {student_id}."
                    )

        for coach_id, coach in self.coaches.items():
            for student_id in coach.get("student_ids", []):
                if student_id not in self.students:
                    raise ValueError(f"Coach {coach_id} references unknown student {student_id}.")
                if self.students[student_id].get("coach_id") != coach_id:
                    raise ValueError(
                        f"Integrity mismatch: coach {coach_id} lists {student_id}, "
                        f"but student's coach_id is {self.students[student_id].get('coach_id')}."
                    )

        for parent_id, parent in self.parents.items():
            for student_id in parent.get("student_ids", []):
                if student_id not in self.students:
                    raise ValueError(f"Parent {parent_id} references unknown student {student_id}.")
                if parent_id not in self.students[student_id].get("parent_ids", []):
                    raise ValueError(
                        f"Integrity mismatch: parent {parent_id} lists {student_id}, "
                        f"but student's parent_ids omits {parent_id}."
                    )

    def next_task_id(self) -> str:
        self.task_seq += 1
        return f"T-{self.task_seq:04d}"

    def next_feedback_id(self) -> str:
        self.feedback_seq += 1
        return f"FB-{self.feedback_seq:04d}"

    def append_action_log(
        self,
        tool: str,
        caller_id: str,
        role: str,
        args: dict[str, Any],
        result_summary: dict[str, Any],
    ) -> None:
        """Append a single JSON line to actions_log.jsonl using meta.now."""
        record = {
            "timestamp": self.now_iso,
            "tool": tool,
            "caller_id": caller_id,
            "role": role,
            "args": args,
            "result_summary": result_summary,
        }
        with self.action_log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def reset(self) -> None:
        """Reload all datasets from disk and clear actions_log.jsonl."""
        self.load()
        if self.action_log_path.exists():
            self.action_log_path.unlink()


store = DataStore()
