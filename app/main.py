"""FastAPI application entrypoint exposing /tools, /tools/{tool_name}, and /reset."""

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from app.errors import ErrorCode, ToolError
from app.schemas import ToolCallEnvelope
from app.store import store
from app.tools import TOOL_REGISTRY

app = FastAPI(
    title="Alcovia Tool Service",
    description="HTTP tool layer for Alcovia teen, parent, and coach workflows.",
    version="1.0.0",
)


def _error_response(status_code: int, code: ErrorCode, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"ok": False, "error": {"code": code.value, "message": message}},
    )


@app.exception_handler(ToolError)
async def tool_error_handler(_request: Request, exc: ToolError) -> JSONResponse:
    return _error_response(exc.status_code, exc.code, exc.message)


@app.exception_handler(RequestValidationError)
async def request_validation_error_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    errors = exc.errors()
    if errors:
        first = errors[0]
        loc = ".".join(str(part) for part in first.get("loc", []) if part != "body")
        msg = first.get("msg", "Invalid request payload.")
        detail = f"{loc}: {msg}" if loc else msg
    else:
        detail = "Invalid request payload."
    return _error_response(400, ErrorCode.INVALID_REQUEST, detail)


@app.get("/tools")
def list_tools() -> dict[str, Any]:
    """Return the machine-readable catalog of all 8 tools and their JSON schemas."""
    catalog = []
    for spec in TOOL_REGISTRY.values():
        catalog.append(
            {
                "name": spec.name,
                "description": spec.description,
                "args_schema": spec.args_model.model_json_schema(by_alias=True),
            }
        )
    return {"tools": catalog}


@app.post("/tools/{tool_name}")
def call_tool(tool_name: str, envelope: ToolCallEnvelope) -> dict[str, Any]:
    """Validate envelope + tool args, run authorization and handler, and return result."""
    spec = TOOL_REGISTRY.get(tool_name)
    if spec is None:
        return _error_response(  # type: ignore[return-value]
            404,
            ErrorCode.NOT_FOUND,
            f"Unknown tool '{tool_name}'.",
        )

    try:
        parsed_args = spec.args_model.model_validate(envelope.args)
    except ValidationError as exc:
        first = exc.errors()[0] if exc.errors() else {}
        loc = ".".join(str(part) for part in first.get("loc", []))
        msg = first.get("msg", "Invalid tool arguments.")
        detail = f"{loc}: {msg}" if loc else msg
        raise ToolError(ErrorCode.INVALID_REQUEST, detail) from exc

    data = spec.handler(store, envelope.caller_id, envelope.role, parsed_args)
    return {"ok": True, "data": data}


@app.post("/reset")
def reset_state() -> dict[str, bool]:
    """Restore in-memory datasets from disk and clear actions_log.jsonl."""
    store.reset()
    return {"ok": True}
