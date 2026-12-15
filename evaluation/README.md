# Evaluation procedure

Run the tests and manual checks from the repository root.

## 1. Automated tests

```bash
pip install -r requirements-dev.txt
pytest
```

The automated suite covers supported parsing formats, malformed lines, severity mapping, grouping threshold/window behavior, and HTTP validation responses. It intentionally does not call Gemini or require a running PostgreSQL database.

## 2. Ten retrieval queries

Requirements: API running, PostgreSQL available, runbooks already embedded, and a valid Gemini API key.

```bash
python scripts/evaluate_retrieval.py
```

The script submits the ten benchmark queries to `POST /runbooks/search`, checks whether the expected source/section appears in the top five, prints hit@5, and writes `evaluation/retrieval_results.csv`. Review each result manually. `expected_chunk_in_top_5` is a simple target-presence check, not a semantic relevance label. Fill `reviewer_relevant` and `reviewer_notes` after reviewing the actual passage.

Expected targets are based on the three checked-in runbooks: Payment Gateway Timeouts, Database Connection Failures, and HTTP 5xx Error Spikes.

## 3. Ten AI report scenarios

Upload `evaluation/ai_report_scenarios.log` once through the dashboard (Application format). It contains ten distinct groups with three repeated errors per group; the detector should create ten incidents if each group parses as expected.

For speed, review at least eight distinct incident reports. For each selected incident:

1. Open the incident and confirm service, message, occurrence count and time range against its three logs.
2. Click **Investigate with AI**.
3. Check that each possible cause is supported by one or more visible runbook/log evidence items; plausible is not the same as proven.
4. Check that recommended actions match the cited guidance and that limitations disclose missing external telemetry.
5. Confirm evidence references point to actual log/runbook IDs in the returned report.
6. Record the incident ID and verdict in `ai_report_review_template.csv`. Use `pass`, `review`, or `fail`; do not leave failed or unsupported claims unrecorded.

Do not fill the template with assumed passes. The 10 rows are blank review slots, not completed evaluations.

## 4. Known failure cases

Read `KNOWN_FAILURE_CASES.md`. At minimum, be ready to explain:

- unsupported/malformed log lines are returned as invalid rather than silently treated as valid records;
- Gemini 503 availability failures stop the investigation with a safe API error, with diagnostic details kept in server logs;
- low/weak retrieval matches can produce `not_enough_evidence`, and a prototype threshold/LLM relevance judgment can still be wrong.
