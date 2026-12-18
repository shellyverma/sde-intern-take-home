import unittest

from app.authorization import AuthorizationService
from app.errors import ToolError
from app.repository import JsonRepository
from app.services import ToolService


class ReadToolTests(unittest.TestCase):
    def setUp(self) -> None:
        repository = JsonRepository()
        self.service = ToolService(repository, AuthorizationService(repository))

    def test_parent_lists_only_linked_students_and_safe_fields(self) -> None:
        result = self.service.list_students("P004", "parent")

        self.assertEqual([student["student_id"] for student in result["students"]], ["ST006", "ST005"])
        self.assertNotIn("phone", result["students"][0])
        self.assertNotIn("parent_ids", result["students"][0])

    def test_name_filter_is_case_and_whitespace_tolerant(self) -> None:
        result = self.service.list_students("C02", "coach", "  AARAV  ")

        self.assertEqual(
            [student["student_id"] for student in result["students"]],
            ["ST011", "ST003"],
        )

    def test_teen_cannot_read_another_students_roadmap(self) -> None:
        with self.assertRaises(ToolError) as context:
            self.service.get_roadmap("ST001", "teen", "ST002")

        self.assertEqual(context.exception.code, "forbidden")

    def test_missing_roadmap_is_not_found_after_authorization(self) -> None:
        with self.assertRaises(ToolError) as context:
            self.service.get_roadmap("P015", "parent", "ST015")

        self.assertEqual(context.exception.code, "not_found")

    def test_upcoming_sessions_use_meta_now_and_are_sorted(self) -> None:
        result = self.service.list_sessions("ST001", "teen", "ST001", "upcoming")

        self.assertEqual([session["session_id"] for session in result["sessions"]], ["S001", "S016"])
        self.assertNotIn("internal_note", result["sessions"][0])
        self.assertIn("summary", result["sessions"][0])

    def test_progress_range_is_inclusive_and_supports_mixed_dates(self) -> None:
        result = self.service.get_progress("P002", "parent", "ST002", "2026-12-07", "2026-12-17")

        self.assertEqual([entry["log_id"] for entry in result["entries"]], ["L005", "L006"])
        self.assertNotIn("logged_by", result["entries"][0])

    def test_invalid_progress_range_is_rejected(self) -> None:
        with self.assertRaises(ToolError) as context:
            self.service.get_progress("P012", "parent", "ST012", "2026-12-22", "2026-12-21")

        self.assertEqual(context.exception.code, "invalid_request")

    def test_public_faq_search_hides_internal_entries(self) -> None:
        result = self.service.search_faqs("ST004", "teen", "retention discount")

        self.assertEqual(result["results"], [])

    def test_faq_search_returns_best_match_first(self) -> None:
        result = self.service.search_faqs("ST004", "teen", "how long is a mentor session")

        self.assertEqual(result["results"][0]["faq_id"], "F004")
        self.assertNotIn("audience", result["results"][0])

    def test_empty_faq_query_is_rejected(self) -> None:
        with self.assertRaises(ToolError) as context:
            self.service.search_faqs("ST004", "teen", "   ")

        self.assertEqual(context.exception.code, "invalid_request")


if __name__ == "__main__":
    unittest.main()
