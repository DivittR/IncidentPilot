# Known limitations and failure cases

This is a prototype. These are observed design limits and plausible failure modes to test; they are not measured production reliability claims.

| Area | Failure case | Current behavior / handling | What remains limited |
|---|---|---|---|
| Parsing | A line does not match the supported JSON, application text, or Apache format. | The line is returned in `invalid_lines`; the upload can still process valid lines. | It is not a general-purpose parser for arbitrary log formats. |
| Grouping | Fewer than three matching ERROR/CRITICAL records occur. | No incident is emitted for that group. | INFO/WARNING are not grouped; matching is based on service, severity and normalized message. |
| Grouping window | A matching error arrives more than five minutes after the group's first record. | It starts a separate group. | The window is measured from the group's start, not a rolling last-event window. |
| Timestamps | A log timestamp has no timezone. | Persistence treats it as UTC; PostgreSQL may display the same instant in the database session timezone. | Producers should send explicit offsets where possible; naive timestamps are an assumption. |
| Retrieval | Relevant guidance is below the prototype 0.70 cosine threshold, or an unrelated passage scores highly. | Only candidates above threshold proceed to Gemini relevance validation. | The threshold is heuristic and has not been calibrated on a large labeled dataset. |
| Relevance / generation | Gemini returns HTTP 503 or another API error. | The API returns a safe generic error; detailed exception information is written to server logs. | The user may need to retry. Provider availability is outside this application's control. |
| Relevance | The model judges a useful runbook irrelevant, or accepts a weak match. | An irrelevant judgment returns `not_enough_evidence`; an accepted judgment proceeds with visible evidence and limitations. | LLM relevance checks can make mistakes; manual review is required. |
| Ingestion | The same sample file is uploaded repeatedly. | Each upload is stored as new logs and may create new incidents. | Upload deduplication is not implemented. |
| Tool calling | Gemini requests an unapproved function, malformed arguments, or a different incident ID. | Backend Pydantic validation rejects the request; only the fixed read-only tool is allowlisted. | The current agent has one approved function, not a general-purpose tool framework. |

Do not claim improved accuracy, precision, recall, latency, or reliability unless a repeatable measurement has actually been run and recorded.
