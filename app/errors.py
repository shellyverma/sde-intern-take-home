"""Standard error responses for the Alcovia HTTP service."""

from __future__ import annotations

from typing import Literal

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

ErrorCode = Literal["forbidden", "not_found", "invalid_request", "needs_clarification"]


class ToolError(Exception):
    """A business-level error that should use the assignment error envelope."""

    def __init__(self, code: ErrorCode, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def error_body(code: ErrorCode, message: str) -> dict[str, object]:
    """Build the assignment's required failed-response envelope."""

    return {"ok": False, "error": {"code": code, "message": message}}


def error_response(
    code: ErrorCode,
    message: str,
    status_code: int = 422,
) -> JSONResponse:
    """Build an HTTP response using the standard failed-response envelope."""

    return JSONResponse(status_code=status_code, content=error_body(code, message))


async def request_validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Convert malformed JSON and Pydantic failures into assignment errors."""

    return error_response(
        "invalid_request",
        "The request body is invalid.",
        status_code=422,
    )


async def tool_exception_handler(request: Request, exc: ToolError) -> JSONResponse:
    """Convert expected tool failures into the assignment error envelope."""

    return error_response(exc.code, exc.message)


def register_error_handlers(app: FastAPI) -> None:
    """Register centralized FastAPI validation handling on an application."""

    app.add_exception_handler(RequestValidationError, request_validation_exception_handler)
    app.add_exception_handler(ToolError, tool_exception_handler)
