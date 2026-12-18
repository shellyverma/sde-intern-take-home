"""Load and query the synthetic Alcovia data without changing source files."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any


DATA_FILES = (
    "students",
    "parents",
    "coaches",
    "roadmaps",
    "sessions",
    "progress_logs",
    "faqs",
    "meta",
)


class JsonRepository:
    """In-memory view of the JSON dataset with reset support."""

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = data_dir or Path(__file__).resolve().parent.parent / "data"
        self._original_data = self._load_data()
        self._data = copy.deepcopy(self._original_data)

    def _load_data(self) -> dict[str, Any]:
        """Load each required JSON file from the configured data directory."""

        data: dict[str, Any] = {}
        for name in DATA_FILES:
            file_path = self.data_dir / f"{name}.json"
            with file_path.open(encoding="utf-8") as file:
                data[name] = json.load(file)
        return data

    @property
    def students(self) -> list[dict[str, Any]]:
        return self._data["students"]

    @property
    def parents(self) -> list[dict[str, Any]]:
        return self._data["parents"]

    @property
    def coaches(self) -> list[dict[str, Any]]:
        return self._data["coaches"]

    @property
    def roadmaps(self) -> list[dict[str, Any]]:
        return self._data["roadmaps"]

    @property
    def sessions(self) -> list[dict[str, Any]]:
        return self._data["sessions"]

    @property
    def progress_logs(self) -> list[dict[str, Any]]:
        return self._data["progress_logs"]

    @property
    def faqs(self) -> list[dict[str, Any]]:
        return self._data["faqs"]

    @property
    def meta(self) -> dict[str, Any]:
        return self._data["meta"]

    def get_student(self, student_id: str) -> dict[str, Any] | None:
        return next(
            (student for student in self.students if student["student_id"] == student_id),
            None,
        )

    def get_parent(self, parent_id: str) -> dict[str, Any] | None:
        return next(
            (parent for parent in self.parents if parent["parent_id"] == parent_id),
            None,
        )

    def get_coach(self, coach_id: str) -> dict[str, Any] | None:
        return next(
            (coach for coach in self.coaches if coach["coach_id"] == coach_id),
            None,
        )

    def get_roadmap(self, student_id: str) -> dict[str, Any] | None:
        return next(
            (roadmap for roadmap in self.roadmaps if roadmap["student_id"] == student_id),
            None,
        )

    def get_session(self, session_id: str) -> dict[str, Any] | None:
        return next(
            (session for session in self.sessions if session["session_id"] == session_id),
            None,
        )

    def reset(self) -> None:
        """Restore the in-memory state to the data loaded at startup."""

        self._data = copy.deepcopy(self._original_data)
