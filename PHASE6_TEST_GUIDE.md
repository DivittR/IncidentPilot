# IncidentPilot — Phase 6 function-calling test guide

## Apply the patch

Extract the included files into the project root, replacing existing files.
Keep `.env` private and unchanged.

## Create a feature branch from merged Phase 5

```bash
git switch main
git pull origin main
git switch -c feature/phase-6-function-calling
git push -u origin feature/phase-6-function-calling
```

If this branch already exists, switch to it instead of creating it again.

## Verify Google Gen AI SDK

Phase 5 already installed this dependency:

```bash
pip show google-genai
```

No additional dependency is required.

## Test tool argument validation and unknown IDs

With PostgreSQL running and `.venv` activated:

```bash
python test_incident_tools.py
```

Expected:
- valid tool arguments pass
- unknown function name rejected
- malformed arguments rejected
- extra arguments rejected
- incident ID mismatch rejected
- unknown valid-format ID returns found=false

All checks are read-only.

## Restart FastAPI

Stop Uvicorn with Ctrl+C in its terminal, then run:

```bash
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs`.

## Test the function-calling cycle

Call:

`POST /incidents/INC-480017AD/investigate`

Expected HTTP 200, with response field:

```json
{
  "tool_execution": {
    "tool_name": "get_incident_metrics",
    "executed_by": "backend",
    "status": "executed",
    "returned_fields": [
      "error_examples",
      "event_time_range",
      "found",
      "incident_id",
      "linked_log_count",
      "message",
      "service",
      "severity",
      "stored_occurrence_count"
    ]
  }
}
```

This verifies:
1. Gemini requests the declared function.
2. Backend allowlist and Pydantic validation run.
3. Backend executes fixed read-only SQLAlchemy queries.
4. Backend sends the function result back to Gemini.
5. Gemini returns the final structured investigation.

## Test route-level unknown ID

Call:

`POST /incidents/INC-DOES-NOT-EXIST/investigate`

Expected HTTP 404. The endpoint checks incident existence before making Gemini calls.

## Safety properties

- Only `get_incident_metrics` is allowlisted.
- SDK automatic Python function execution is disabled.
- Pydantic strict validation rejects malformed and extra arguments.
- Tool incident ID must match the route's selected incident.
- The database operation uses fixed read-only SQLAlchemy queries.
- The model cannot submit SQL or choose tables, columns, filters, or ordering.
- No write, delete, shell, filesystem, network, or arbitrary Python tool is exposed.
- Function calling mode is forced for this small demonstration so the call/execute/result cycle is consistently observable. Only the one approved function is available.
