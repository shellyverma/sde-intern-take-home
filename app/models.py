"""Pydantic request models for the Alcovia tool API."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, Field


Role = Literal["teen", "parent", "coach"]
SessionFilter = Literal["upcoming", "past"]


class ListStudentsArgs(BaseModel):
    name: str | None = None


class GetRoadmapArgs(BaseModel):
    student_id: str


class ListSessionsArgs(BaseModel):
    student_id: str
    status: SessionFilter | None = None


class GetProgressArgs(BaseModel):
    student_id: str
    from_date: Annotated[str | None, Field(alias="from")] = None
    to_date: Annotated[str | None, Field(alias="to")] = None

    model_config = {"populate_by_name": True}


class SearchFaqsArgs(BaseModel):
    query: str


class RescheduleSessionArgs(BaseModel):
    session_id: str
    new_datetime: str


class EscalateToCoachArgs(BaseModel):
    student_id: str
    reason: str
    summary: str


class LogFeedbackArgs(BaseModel):
    student_id: str
    text: str


class ToolRequest(BaseModel):
    """Common request envelope shared by all eight tools."""

    caller_id: str
    role: Role


class ListStudentsRequest(ToolRequest):
    args: ListStudentsArgs


class GetRoadmapRequest(ToolRequest):
    args: GetRoadmapArgs


class ListSessionsRequest(ToolRequest):
    args: ListSessionsArgs


class GetProgressRequest(ToolRequest):
    args: GetProgressArgs


class SearchFaqsRequest(ToolRequest):
    args: SearchFaqsArgs


class RescheduleSessionRequest(ToolRequest):
    args: RescheduleSessionArgs


class EscalateToCoachRequest(ToolRequest):
    args: EscalateToCoachArgs


class LogFeedbackRequest(ToolRequest):
    args: LogFeedbackArgs
