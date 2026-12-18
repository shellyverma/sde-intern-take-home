# Alcovia Tool Service

HTTP tool layer for the Alcovia SDE Intern take-home assignment. It provides safe, authorized data access and simple actions for teens, parents, and coaches. The original brief is in [ASSIGNMENT.md](ASSIGNMENT.md); all supplied data is synthetic.

- [ASSIGNMENT.md](ASSIGNMENT.md): the brief. Start here.
- `data/`: the dataset you build on.

## Backend setup

The backend uses Python, FastAPI, and Uvicorn. Create and activate a virtual environment, then install the dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Start the development server from the repository root:

```bash
uvicorn app.main:app --reload
```

The health check is available at http://127.0.0.1:8000/health and should return:

```json
{"status":"ok"}
```

Interactive API documentation is available at http://127.0.0.1:8000/docs.

## API

The service also provides `GET /health`, `GET /tools`, and `POST /reset`.

All tool calls use:

```json
{
  "caller_id": "P001",
  "role": "parent",
  "args": {}
}
```

Tool calls are made with `POST /tools/<tool_name>`:

| Tool | Arguments |
|---|---|
| `list_students` | `name` optional |
| `get_roadmap` | `student_id` |
| `list_sessions` | `student_id`, `status` optional: `upcoming` or `past` |
| `get_progress` | `student_id`, `from` and `to` optional, inclusive |
| `search_faqs` | `query` |
| `reschedule_session` | `session_id`, future timezone-aware `new_datetime` |
| `escalate_to_coach` | `student_id`, `reason`, `summary` |
| `log_feedback` | `student_id`, `text` |

Successful tool calls return `{ "ok": true, "data": {} }`. Failures return `{ "ok": false, "error": { "code": "...", "message": "..." } }`, where the code is `forbidden`, `not_found`, `invalid_request`, or `needs_clarification`.

`GET /tools` exposes model-readable descriptions and JSON schemas for all eight tools. `POST /reset` restores the original in-memory data and clears `actions_log.jsonl`. Successful action calls append one JSON object per line to that log; no action sends a message externally.

## Important decisions

- The caller’s role determines access: teens can access themselves, parents their linked children, and coaches their assigned students.
- Responses use explicit safe fields; phone numbers, emails, parent IDs, and internal session notes are not returned.
- `meta.json` supplies the current time. Scheduled sessions after that time are upcoming; completed, cancelled, and elapsed sessions are past.
- Progress dates support both `YYYY-MM-DD` and the inconsistent `DD/MM/YYYY` values present in the dataset. Invalid progress records are skipped rather than guessed.
- Public FAQs are visible to everyone; internal FAQs are visible to coaches only. FAQ matches require an exact question phrase or meaningful question-term overlap, with newer entries preferred for ties.
- Rescheduling is allowed only for authorized callers and scheduled sessions, with a valid future timezone-aware datetime. The conflicting FAQ notice/monthly-limit policies are not inferred as tool rules.

## Tests

Run the complete standard-library test suite with:

```bash
.venv/bin/python -m unittest discover -s tests -v
```
