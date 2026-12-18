"""HTTP routes for the read-only Alcovia tools."""

from fastapi import APIRouter

from app.models import (
    EscalateToCoachRequest,
    GetProgressRequest,
    GetRoadmapRequest,
    LogFeedbackRequest,
    ListSessionsRequest,
    ListStudentsRequest,
    RescheduleSessionRequest,
    SearchFaqsRequest,
)
from app.services import ToolService
from app.tool_catalog import tool_definitions


def create_tools_router(service: ToolService) -> APIRouter:
    router = APIRouter(prefix="/tools", tags=["tools"])

    @router.get("")
    def list_tools() -> dict[str, object]:
        return {"tools": tool_definitions()}

    @router.post("/list_students")
    def list_students(request: ListStudentsRequest) -> dict[str, object]:
        return {"ok": True, "data": service.list_students(request.caller_id, request.role, request.args.name)}

    @router.post("/get_roadmap")
    def get_roadmap(request: GetRoadmapRequest) -> dict[str, object]:
        return {"ok": True, "data": service.get_roadmap(request.caller_id, request.role, request.args.student_id)}

    @router.post("/list_sessions")
    def list_sessions(request: ListSessionsRequest) -> dict[str, object]:
        data = service.list_sessions(
            request.caller_id,
            request.role,
            request.args.student_id,
            request.args.status,
        )
        return {"ok": True, "data": data}

    @router.post("/get_progress")
    def get_progress(request: GetProgressRequest) -> dict[str, object]:
        data = service.get_progress(
            request.caller_id,
            request.role,
            request.args.student_id,
            request.args.from_date,
            request.args.to_date,
        )
        return {"ok": True, "data": data}

    @router.post("/search_faqs")
    def search_faqs(request: SearchFaqsRequest) -> dict[str, object]:
        return {"ok": True, "data": service.search_faqs(request.caller_id, request.role, request.args.query)}

    @router.post("/reschedule_session")
    def reschedule_session(request: RescheduleSessionRequest) -> dict[str, object]:
        data = service.reschedule_session(
            request.caller_id,
            request.role,
            request.args.session_id,
            request.args.new_datetime,
        )
        return {"ok": True, "data": data}

    @router.post("/escalate_to_coach")
    def escalate_to_coach(request: EscalateToCoachRequest) -> dict[str, object]:
        data = service.escalate_to_coach(
            request.caller_id,
            request.role,
            request.args.student_id,
            request.args.reason,
            request.args.summary,
        )
        return {"ok": True, "data": data}

    @router.post("/log_feedback")
    def log_feedback(request: LogFeedbackRequest) -> dict[str, object]:
        data = service.log_feedback(
            request.caller_id,
            request.role,
            request.args.student_id,
            request.args.text,
        )
        return {"ok": True, "data": data}

    return router
