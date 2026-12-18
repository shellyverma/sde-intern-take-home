import unittest
from pathlib import Path

from app.authorization import AuthorizationService
from app.repository import DATA_FILES, JsonRepository


class RepositoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.repository = JsonRepository()

    def test_loads_all_assignment_datasets(self) -> None:
        self.assertEqual(len(self.repository.students), 15)
        self.assertEqual(len(self.repository.parents), 15)
        self.assertEqual(len(self.repository.coaches), 3)
        self.assertEqual(len(self.repository.roadmaps), 14)
        self.assertEqual(len(self.repository.sessions), 69)
        self.assertEqual(len(self.repository.progress_logs), 57)
        self.assertEqual(len(self.repository.faqs), 24)
        self.assertEqual(self.repository.meta["now"], "2026-12-21T10:00:00+05:30")

    def test_expected_json_files_are_read(self) -> None:
        data_dir = Path(__file__).resolve().parent.parent / "data"
        self.assertEqual(
            {f"{name}.json" for name in DATA_FILES},
            {path.name for path in data_dir.glob("*.json") if path.name != "sample_calls.json"},
        )

    def test_reset_restores_original_in_memory_state(self) -> None:
        original_start = self.repository.get_session("S001")["start"]
        self.repository.get_session("S001")["start"] = "changed"

        self.repository.reset()

        self.assertEqual(self.repository.get_session("S001")["start"], original_start)

    def test_source_json_files_are_not_modified_by_reset(self) -> None:
        data_path = Path(__file__).resolve().parent.parent / "data" / "sessions.json"
        source_before = data_path.read_text(encoding="utf-8")

        self.repository.get_session("S001")["start"] = "changed"
        self.repository.reset()

        self.assertEqual(data_path.read_text(encoding="utf-8"), source_before)


class AuthorizationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.authorization = AuthorizationService(JsonRepository())

    def test_teen_can_access_only_themselves(self) -> None:
        self.assertEqual(self.authorization.authorized_student_ids("ST001", "teen"), {"ST001"})
        self.assertTrue(self.authorization.can_access_student("ST001", "teen", "ST001"))
        self.assertFalse(self.authorization.can_access_student("ST001", "teen", "ST002"))

    def test_parent_can_access_all_linked_children_only(self) -> None:
        self.assertEqual(
            self.authorization.authorized_student_ids("P004", "parent"),
            {"ST005", "ST006"},
        )
        self.assertTrue(self.authorization.can_access_student("P004", "parent", "ST005"))
        self.assertTrue(self.authorization.can_access_student("P004", "parent", "ST006"))
        self.assertFalse(self.authorization.can_access_student("P004", "parent", "ST001"))

    def test_coach_can_access_assigned_students_only(self) -> None:
        self.assertEqual(
            self.authorization.authorized_student_ids("C01", "coach"),
            {"ST001", "ST002", "ST005", "ST008", "ST012"},
        )
        self.assertTrue(self.authorization.can_access_student("C01", "coach", "ST008"))
        self.assertFalse(self.authorization.can_access_student("C01", "coach", "ST003"))

    def test_invalid_or_unknown_caller_has_no_access(self) -> None:
        self.assertEqual(self.authorization.authorized_student_ids("P001", "teen"), set())
        self.assertEqual(self.authorization.authorized_student_ids("unknown", "parent"), set())
        self.assertEqual(self.authorization.authorized_student_ids("C01", "admin"), set())


if __name__ == "__main__":
    unittest.main()
