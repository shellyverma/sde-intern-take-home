"""Append-only logging and identifiers for successful tool actions."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any


class ActionLogError(Exception):
    """Raised when a successful action cannot be recorded."""


class ActionLogger:
    """Write one minimal JSON record per successful action."""

    def __init__(self, log_path: Path | None = None) -> None:
        self.log_path = log_path or Path(__file__).resolve().parent.parent / "actions_log.jsonl"

    def new_id(self, prefix: str) -> str:
        """Create an identifier that is unique across repeated calls."""

        return f"{prefix}-{uuid.uuid4().hex}"

    def append(self, record: dict[str, Any]) -> None:
        """Append one JSON object, failing before an action is reported as successful."""

        try:
            with self.log_path.open("a", encoding="utf-8") as log_file:
                log_file.write(json.dumps(record, ensure_ascii=False) + "\n")
        except OSError as exc:
            raise ActionLogError("The action could not be recorded.") from exc

    def clear(self) -> None:
        """Clear the action log for future reset behavior."""

        try:
            self.log_path.unlink(missing_ok=True)
        except OSError as exc:
            raise ActionLogError("The action log could not be cleared.") from exc
