"""Model-facing definitions for the Alcovia tools."""

from __future__ import annotations

from typing import Any

from app.models import (
    EscalateToCoachArgs,
    GetProgressArgs,
    GetRoadmapArgs,
    ListSessionsArgs,
    ListStudentsArgs,
    LogFeedbackArgs,
    RescheduleSessionArgs,
    SearchFaqsArgs,
)


TOOL_DEFINITIONS: tuple[tuple[str, str, type[Any]], ...] = (
    (
        "list_students",
        "List students this caller is authorized to act for. Optionally filter by name.",
        ListStudentsArgs,
    ),
    (
        "get_roadmap",
        "Get the goals and milestones for an authorized student.",
        GetRoadmapArgs,
    ),
    (
        "list_sessions",
        "List sessions for an authorized student, optionally filtered as upcoming or past.",
        ListSessionsArgs,
    ),
    (
        "get_progress",
        "Get progress entries for an authorized student, optionally within an inclusive date range.",
        GetProgressArgs,
    ),
    (
        "search_faqs",
        "Search FAQs visible to this caller. Use this for programme questions, not private student data.",
        SearchFaqsArgs,
    ),
    (
        "reschedule_session",
        "Reschedule an authorized student's scheduled session to a valid future timezone-aware datetime.",
        RescheduleSessionArgs,
    ),
    (
        "escalate_to_coach",
        "Create a task for the authorized student's assigned coach with the provided reason and summary.",
        EscalateToCoachArgs,
    ),
    (
        "log_feedback",
        "Record feedback or a complaint for an authorized student.",
        LogFeedbackArgs,
    ),
)


def tool_definitions() -> list[dict[str, Any]]:
    """Return JSON-serializable tool metadata for model tool selection."""

    return [
        {
            "name": name,
            "description": description,
            "input_schema": args_model.model_json_schema(),
        }
        for name, description, args_model in TOOL_DEFINITIONS
    ]
