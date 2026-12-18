"""Authorization rules for callers of the Alcovia tools."""

from __future__ import annotations

from typing import Literal

from app.repository import JsonRepository

Role = Literal["teen", "parent", "coach"]
VALID_ROLES = frozenset({"teen", "parent", "coach"})


class AuthorizationError(Exception):
    """Raised when a caller identity or access request is not authorized."""


class AuthorizationService:
    """Calculate a caller's permitted students in one central place."""

    def __init__(self, repository: JsonRepository) -> None:
        self.repository = repository

    def authorized_student_ids(self, caller_id: str, role: str) -> set[str]:
        """Return the student IDs this caller may act for.

        An unknown caller, invalid role, or mismatched caller/role produces an
        empty set. Routes can later translate that result into the assignment's
        standard error envelope.
        """

        if role not in VALID_ROLES:
            return set()

        if role == "teen":
            student = self.repository.get_student(caller_id)
            return {caller_id} if student is not None else set()

        if role == "parent":
            parent = self.repository.get_parent(caller_id)
            return set(parent["student_ids"]) if parent is not None else set()

        coach = self.repository.get_coach(caller_id)
        return set(coach["student_ids"]) if coach is not None else set()

    def can_access_student(self, caller_id: str, role: str, student_id: str) -> bool:
        """Return whether the caller may access the requested student."""

        return student_id in self.authorized_student_ids(caller_id, role)

    def require_student_access(self, caller_id: str, role: str, student_id: str) -> None:
        """Raise AuthorizationError unless the caller may access the student."""

        if not self.can_access_student(caller_id, role, student_id):
            raise AuthorizationError(
                f"Caller {caller_id!r} is not authorized to access student {student_id!r}."
            )
