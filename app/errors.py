"""Error types and error code definitions for the Alcovia tool service."""

from enum import Enum


class ErrorCode(str, Enum):
    """Standardized error codes returned in tool error envelopes."""

    FORBIDDEN = "forbidden"
    NOT_FOUND = "not_found"
    INVALID_REQUEST = "invalid_request"
    NEEDS_CLARIFICATION = "needs_clarification"


class ToolError(Exception):
    """Domain exception raised by authorization and tool handlers."""

    def __init__(self, code: ErrorCode, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        if status_code is not None:
            self.status_code = status_code
        elif code == ErrorCode.FORBIDDEN:
            self.status_code = 403
        elif code == ErrorCode.NOT_FOUND:
            self.status_code = 404
        else:
            self.status_code = 400
