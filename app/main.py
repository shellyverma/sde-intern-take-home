"""HTTP entry point for the Alcovia tool service."""

from fastapi import FastAPI

from app.errors import register_error_handlers
from app.authorization import AuthorizationService
from app.actions import ActionLogger
from app.repository import JsonRepository
from app.routes import create_tools_router
from app.services import ToolService


app = FastAPI(
    title="Alcovia Tool Service",
    description="Backend service for the Alcovia assistant tools.",
    version="0.1.0",
)

register_error_handlers(app)

repository = JsonRepository()
authorization = AuthorizationService(repository)
action_logger = ActionLogger()
tool_service = ToolService(repository, authorization, action_logger)
app.include_router(create_tools_router(tool_service))


@app.post("/reset", tags=["system"])
def reset() -> dict[str, object]:
    tool_service.reset()
    return {"ok": True, "data": {"reset": True}}


@app.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    """Report whether the service is running."""

    return {"status": "ok"}
