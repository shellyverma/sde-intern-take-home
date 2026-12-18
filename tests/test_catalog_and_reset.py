import tempfile
import unittest
from pathlib import Path

from app.actions import ActionLogger
from app.authorization import AuthorizationService
from app.errors import ToolError
from app.repository import JsonRepository
from app.services import ToolService
from app.tool_catalog import tool_definitions


class ToolCatalogTests(unittest.TestCase):
    def test_catalog_lists_all_tools_with_descriptions_and_argument_schemas(self) -> None:
        definitions = tool_definitions()

        self.assertEqual(
            [definition["name"] for definition in definitions],
            [
                "list_students",
                "get_roadmap",
                "list_sessions",
                "get_progress",
                "search_faqs",
                "reschedule_session",
                "escalate_to_coach",
                "log_feedback",
            ],
        )
        for definition in definitions:
            self.assertTrue(definition["description"])
            self.assertIn("properties", definition["input_schema"])

        progress_schema = next(
            definition["input_schema"]
            for definition in definitions
            if definition["name"] == "get_progress"
        )
        self.assertIn("from", progress_schema["properties"])
        self.assertIn("to", progress_schema["properties"])


class ResetTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.repository = JsonRepository()
        logger = ActionLogger(Path(self.temp_dir.name) / "actions_log.jsonl")
        self.service = ToolService(self.repository, AuthorizationService(self.repository), logger)
        self.log_path = logger.log_path

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_reset_restores_session_and_clears_action_log(self) -> None:
        original_start = self.repository.get_session("S005")["start"]
        self.service.reschedule_session("P014", "parent", "S005", "2026-12-28T17:30:00+05:30")
        self.assertTrue(self.log_path.exists())

        self.service.reset()

        self.assertEqual(self.repository.get_session("S005")["start"], original_start)
        self.assertFalse(self.log_path.exists())
        sessions = self.service.list_sessions("P014", "parent", "ST014", "upcoming")
        session = next(item for item in sessions["sessions"] if item["session_id"] == "S005")
        self.assertEqual(session["start"], original_start)

    def test_reset_failure_does_not_claim_success(self) -> None:
        failing_logger = ActionLogger(Path(self.temp_dir.name))
        repository = JsonRepository()
        service = ToolService(repository, AuthorizationService(repository), failing_logger)
        original_start = repository.get_session("S005")["start"]
        repository.get_session("S005")["start"] = "changed"

        with self.assertRaises(ToolError) as context:
            service.reset()

        self.assertEqual(context.exception.code, "invalid_request")
        self.assertEqual(repository.get_session("S005")["start"], "changed")
        self.assertNotEqual(repository.get_session("S005")["start"], original_start)


if __name__ == "__main__":
    unittest.main()
