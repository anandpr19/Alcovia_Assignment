"""Time and date utilities anchored to data/meta.json (never system clock)."""

from datetime import date, datetime
import json
from pathlib import Path

from app.errors import ErrorCode, ToolError


def load_meta_now(data_dir: Path) -> tuple[datetime, str]:
    """Load the fixed 'now' timestamp and timezone string from meta.json."""
    meta_path = data_dir / "meta.json"
    with meta_path.open("r", encoding="utf-8") as f:
        meta = json.load(f)
    now_str = meta["now"]
    return parse_iso_datetime(now_str), now_str


def parse_iso_datetime(value: str) -> datetime:
    """Parse an ISO-8601 datetime string (handling 'Z' and offsets) into a timezone-aware datetime."""
    if not isinstance(value, str) or not value.strip():
        raise ToolError(ErrorCode.INVALID_REQUEST, "Datetime value must be a non-empty ISO-8601 string.")
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise ToolError(
            ErrorCode.INVALID_REQUEST,
            f"Invalid ISO-8601 datetime format: '{value}'.",
        ) from exc
    if dt.tzinfo is None:
        raise ToolError(
            ErrorCode.INVALID_REQUEST,
            f"Datetime '{value}' must include a timezone offset (e.g. +05:30 or Z).",
        )
    return dt


def parse_flexible_date(value: str) -> date:
    """Parse a date string in YYYY-MM-DD or DD/MM/YYYY format."""
    if not isinstance(value, str) or not value.strip():
        raise ToolError(ErrorCode.INVALID_REQUEST, "Date value must be a non-empty string.")
    raw = value.strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    raise ToolError(
        ErrorCode.INVALID_REQUEST,
        f"Invalid date format: '{value}'. Expected YYYY-MM-DD.",
    )


def is_session_upcoming(session: dict, now: datetime) -> bool:
    """Classify a session as upcoming using its parsed start time vs meta.now, excluding cancelled."""
    if session.get("status") == "cancelled":
        return False
    return parse_iso_datetime(session["start"]) > now
