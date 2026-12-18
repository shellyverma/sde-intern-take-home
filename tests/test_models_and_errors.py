import asyncio
import json
import unittest

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError

from app.errors import (
    error_body,
    register_error_handlers,
    request_validation_exception_handler,
)
from app.models import (
    EscalateToCoachRequest,
    GetProgressRequest,
    ListSessionsRequest,
    ListStudentsRequest,
    LogFeedbackRequest,
    SearchFaqsRequest,
)


class RequestModelTests(unittest.TestCase):
    def test_all_tool_requests_use_common_identity_fields(self) -> None:
        requests = [
            ListStudentsRequest(caller_id="P001", role="parent", args={}),
            ListSessionsRequest(
                caller_id="ST001",
                role="teen",
                args={"student_id": "ST001", "status": "upcoming"},
            ),
            GetProgressRequest(
                caller_id="P012",
                role="parent",
                args={"student_id": "ST012", "from": "2026-11-01"},
            ),
            SearchFaqsRequest(
                caller_id="ST004",
                role="teen",
                args={"query": "mentor session"},
            ),
            EscalateToCoachRequest(
                caller_id="P009",
                role="parent",
                args={"student_id": "ST009", "reason": "support", "summary": "Please help."},
            ),
            LogFeedbackRequest(
                caller_id="ST010",
                role="teen",
                args={"student_id": "ST010", "text": "The workshop was useful."},
            ),
        ]

        for request in requests:
            self.assertIn(request.role, {"teen", "parent", "coach"})
            self.assertIsNotNone(request.args)

    def test_progress_date_aliases_match_assignment_names(self) -> None:
        request = GetProgressRequest(
            caller_id="P012",
            role="parent",
            args={"student_id": "ST012", "from": "2026-11-01", "to": "2026-12-21"},
        )

        self.assertEqual(request.args.from_date, "2026-11-01")
        self.assertEqual(request.args.to_date, "2026-12-21")
        self.assertEqual(request.args.model_dump(by_alias=True)["from"], "2026-11-01")

    def test_invalid_role_and_missing_required_argument_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ListStudentsRequest(caller_id="P001", role="admin", args={})

        with self.assertRaises(ValueError):
            ListSessionsRequest(caller_id="ST001", role="teen", args={})

    def test_models_do_not_add_business_rules_to_free_text(self) -> None:
        request = LogFeedbackRequest(
            caller_id="ST010",
            role="teen",
            args={"student_id": "ST010", "text": "  feedback with spaces  "},
        )

        self.assertEqual(request.args.text, "  feedback with spaces  ")


class ErrorHandlingTests(unittest.TestCase):
    def test_error_body_matches_assignment_envelope(self) -> None:
        self.assertEqual(
            error_body("forbidden", "Access denied."),
            {
                "ok": False,
                "error": {"code": "forbidden", "message": "Access denied."},
            },
        )

    def test_fastapi_validation_errors_use_assignment_envelope(self) -> None:
        app = FastAPI()
        register_error_handlers(app)

        self.assertIn(RequestValidationError, app.exception_handlers)
        response = asyncio.run(
            request_validation_exception_handler(
                Request({"type": "http"}),
                RequestValidationError(
                    [{"type": "missing", "loc": ("body", "args"), "msg": "Field required"}]
                ),
            )
        )

        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            json.loads(response.body),
            {
                "ok": False,
                "error": {
                    "code": "invalid_request",
                    "message": "The request body is invalid.",
                },
            },
        )

    def test_malformed_json_uses_assignment_envelope(self) -> None:
        app = FastAPI()
        register_error_handlers(app)

        response = asyncio.run(
            request_validation_exception_handler(
                Request({"type": "http"}),
                RequestValidationError(
                    [{"type": "json_invalid", "loc": ("body", 0), "msg": "JSON decode error"}]
                ),
            )
        )

        self.assertEqual(response.status_code, 422)
        body = json.loads(response.body)
        self.assertEqual(body["ok"], False)
        self.assertEqual(body["error"]["code"], "invalid_request")


if __name__ == "__main__":
    unittest.main()
