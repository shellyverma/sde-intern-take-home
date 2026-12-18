"""Business logic for the read-only Alcovia tools."""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any

from app.actions import ActionLogError, ActionLogger
from app.authorization import AuthorizationService
from app.errors import ToolError
from app.repository import JsonRepository


FAQ_STOP_WORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "can",
        "do",
        "does",
        "for",
        "how",
        "i",
        "is",
        "my",
        "of",
        "the",
        "to",
        "what",
        "when",
        "where",
    }
)


class ToolService:
    """Execute tools using the repository and centralized authorization."""

    def __init__(
        self,
        repository: JsonRepository,
        authorization: AuthorizationService,
        action_logger: ActionLogger | None = None,
    ) -> None:
        self.repository = repository
        self.authorization = authorization
        self.action_logger = action_logger or ActionLogger()

    def _require_caller(self, caller_id: str, role: str) -> set[str]:
        authorized_ids = self.authorization.authorized_student_ids(caller_id, role)
        if not authorized_ids:
            raise ToolError("forbidden", "The caller identity or role is not authorized.")
        return authorized_ids

    def _require_student_access(self, caller_id: str, role: str, student_id: str) -> dict[str, Any]:
        student = self.repository.get_student(student_id)
        if student is None:
            raise ToolError("not_found", f"Student {student_id!r} was not found.")
        if not self.authorization.can_access_student(caller_id, role, student_id):
            raise ToolError("forbidden", "The caller is not authorized for this student.")
        return student

    @staticmethod
    def _safe_student(student: dict[str, Any]) -> dict[str, Any]:
        return {
            "student_id": student["student_id"],
            "name": student["name"],
            "grade": student["grade"],
            "coach_id": student["coach_id"],
            "status": student["status"],
        }

    @staticmethod
    def _safe_session(session: dict[str, Any]) -> dict[str, Any]:
        return {
            "session_id": session["session_id"],
            "student_id": session["student_id"],
            "type": session["type"],
            "mentor_name": session["mentor_name"],
            "start": session["start"],
            "duration_min": session["duration_min"],
            "status": session["status"],
            "summary": session.get("summary_for_family") or None,
        }

    def list_students(self, caller_id: str, role: str, name: str | None = None) -> dict[str, Any]:
        authorized_ids = self._require_caller(caller_id, role)
        normalized_name = " ".join(name.lower().split()) if name is not None else None
        students = []
        for student in self.repository.students:
            if student["student_id"] not in authorized_ids:
                continue
            if normalized_name is not None:
                student_name = " ".join(student["name"].lower().split())
                if normalized_name not in student_name:
                    continue
            students.append(self._safe_student(student))
        students.sort(key=lambda student: (student["name"].strip().lower(), student["student_id"]))
        return {"students": students}

    def get_roadmap(self, caller_id: str, role: str, student_id: str) -> dict[str, Any]:
        self._require_student_access(caller_id, role, student_id)
        roadmap = self.repository.get_roadmap(student_id)
        if roadmap is None:
            raise ToolError("not_found", f"A roadmap for student {student_id!r} was not found.")
        return {
            "student_id": roadmap["student_id"],
            "updated_at": roadmap["updated_at"],
            "goals": roadmap["goals"],
        }

    def list_sessions(
        self,
        caller_id: str,
        role: str,
        student_id: str,
        status: str | None = None,
    ) -> dict[str, Any]:
        self._require_student_access(caller_id, role, student_id)
        now = self._parse_datetime(self.repository.meta["now"])
        sessions = []
        for session in self.repository.sessions:
            if session["student_id"] != student_id:
                continue
            start = self._parse_datetime(session["start"])
            is_upcoming = session["status"] == "scheduled" and start > now
            if status == "upcoming" and not is_upcoming:
                continue
            if status == "past" and is_upcoming:
                continue
            sessions.append((start, self._safe_session(session)))
        sessions.sort(key=lambda item: item[0])
        return {"sessions": [session for _, session in sessions]}

    def get_progress(
        self,
        caller_id: str,
        role: str,
        student_id: str,
        from_date: str | None = None,
        to_date: str | None = None,
    ) -> dict[str, Any]:
        self._require_student_access(caller_id, role, student_id)
        start_date = self._parse_date(from_date, "from") if from_date else None
        end_date = self._parse_date(to_date, "to") if to_date else None
        if start_date and end_date and start_date > end_date:
            raise ToolError("invalid_request", "The 'from' date must not be after the 'to' date.")

        entries = []
        for entry in self.repository.progress_logs:
            if entry["student_id"].upper() != student_id.upper():
                continue
            entry_date = self._parse_progress_date(entry["date"])
            if entry_date is None:
                continue
            if start_date and entry_date < start_date:
                continue
            if end_date and entry_date > end_date:
                continue
            entries.append(
                (
                    entry_date,
                    {
                        "log_id": entry["log_id"],
                        "student_id": student_id,
                        "date": entry["date"],
                        "text": entry["text"],
                    },
                )
            )
        entries.sort(key=lambda item: (item[0], item[1]["log_id"]))
        return {"entries": [entry for _, entry in entries]}

    def search_faqs(self, caller_id: str, role: str, query: str) -> dict[str, Any]:
        self._require_caller(caller_id, role)
        normalized_query = " ".join(query.lower().split())
        if not normalized_query:
            raise ToolError("invalid_request", "The FAQ query must not be empty.")
        query_words = self._faq_content_words(normalized_query)
        results = []
        for faq in self.repository.faqs:
            if faq["audience"] == "internal" and role != "coach":
                continue
            question = " ".join(faq["question"].lower().split())
            answer = " ".join(faq["answer"].lower().split())
            question_words = self._faq_content_words(question)
            answer_words = self._faq_content_words(answer)
            question_overlap = len(query_words & question_words)
            if normalized_query in question:
                score = 100
            elif question_overlap >= 2:
                score = question_overlap * 10 + len(query_words & answer_words)
            else:
                score = 0
            if score:
                results.append(
                    (
                        score,
                        faq["updated_at"],
                        {
                            "faq_id": faq["faq_id"],
                            "question": faq["question"],
                            "answer": faq["answer"],
                            "updated_at": faq["updated_at"],
                        },
                    )
                )
        results.sort(key=lambda item: (item[0], item[1]), reverse=True)
        return {"results": [result for _, _, result in results]}

    @staticmethod
    def _faq_content_words(value: str) -> set[str]:
        return {
            word
            for word in re.findall(r"[a-z0-9]+", value)
            if word not in FAQ_STOP_WORDS
        }

    def reschedule_session(
        self,
        caller_id: str,
        role: str,
        session_id: str,
        new_datetime: str,
    ) -> dict[str, Any]:
        session = self.repository.get_session(session_id)
        if session is None:
            raise ToolError("not_found", f"Session {session_id!r} was not found.")
        self._require_student_access(caller_id, role, session["student_id"])
        if session["status"] != "scheduled":
            raise ToolError("invalid_request", "Only scheduled sessions can be rescheduled.")

        new_start = self._parse_datetime(new_datetime)
        now = self._parse_datetime(self.repository.meta["now"])
        if new_start <= now:
            raise ToolError("invalid_request", "The new session time must be in the future.")

        self._append_action(
            {
                "action": "reschedule_session",
                "session_id": session_id,
                "student_id": session["student_id"],
                "new_datetime": new_datetime,
            }
        )
        session["start"] = new_datetime
        return {"session": self._safe_session(session)}

    def escalate_to_coach(
        self,
        caller_id: str,
        role: str,
        student_id: str,
        reason: str,
        summary: str,
    ) -> dict[str, Any]:
        student = self._require_student_access(caller_id, role, student_id)
        coach_id = student["coach_id"]
        task_id = self.action_logger.new_id("T")
        self._append_action(
            {
                "action": "escalate_to_coach",
                "task_id": task_id,
                "student_id": student_id,
                "coach_id": coach_id,
                "reason": reason,
                "summary": summary,
            }
        )
        return {"task": {"task_id": task_id, "student_id": student_id, "coach_id": coach_id, "reason": reason}}

    def log_feedback(
        self,
        caller_id: str,
        role: str,
        student_id: str,
        text: str,
    ) -> dict[str, Any]:
        self._require_student_access(caller_id, role, student_id)
        feedback_id = self.action_logger.new_id("FB")
        self._append_action(
            {
                "action": "log_feedback",
                "feedback_id": feedback_id,
                "student_id": student_id,
                "text": text,
            }
        )
        return {"feedback": {"feedback_id": feedback_id, "student_id": student_id}}

    def _append_action(self, record: dict[str, Any]) -> None:
        try:
            self.action_logger.append(record)
        except ActionLogError as exc:
            raise ToolError("invalid_request", str(exc)) from exc

    def reset(self) -> None:
        """Restore data and clear the action log, or report reset failure."""

        try:
            self.action_logger.clear()
        except ActionLogError as exc:
            raise ToolError("invalid_request", str(exc)) from exc
        self.repository.reset()

    @staticmethod
    def _parse_datetime(value: str) -> datetime:
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ToolError("invalid_request", f"Invalid datetime: {value!r}.") from exc
        if parsed.tzinfo is None:
            raise ToolError("invalid_request", "Datetimes must include a timezone.")
        return parsed

    @staticmethod
    def _parse_date(value: str, field_name: str) -> date:
        try:
            return date.fromisoformat(value)
        except ValueError as exc:
            raise ToolError("invalid_request", f"Invalid {field_name} date: {value!r}.") from exc

    @staticmethod
    def _parse_progress_date(value: str) -> date | None:
        for format_string in ("%Y-%m-%d", "%d/%m/%Y"):
            try:
                return datetime.strptime(value, format_string).date()
            except ValueError:
                continue
        return None
