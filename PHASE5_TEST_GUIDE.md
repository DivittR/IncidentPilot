# IncidentPilot — Phase 5 test guide

## Apply

Replace the listed files from this patch in the project root. Keep `.env`
private and unchanged.

## Restart the API

```bash
uvicorn app.main:app --reload
```

## Test A — Relevant payment incident

Call:

`POST /incidents/INC-480017AD/investigate`

Expected:
- HTTP 200
- status `investigation_complete`
- payment-specific runbook chunks pass both vector pre-filter and semantic relevance validation
- report includes actual LOG and RUNBOOK evidence references

## Test B — Unrelated satellite incident

Call:

`POST /incidents/INC-18E81DA5/investigate`

Previous best vector score was 0.6456. The new 0.70 pre-filter should reject it before a report is generated.

Expected:
- HTTP 200
- status `not_enough_evidence`
- `possible_causes` is empty
- `recommended_checks` is empty
- actual linked log references may be returned
- no runbook references are presented as relevant evidence

## Test C — Nonexistent incident

Call:

`POST /incidents/INC-DOES-NOT-EXIST/investigate`

Expected: HTTP 404.

## Interpretation

The 0.70 value is calibrated only against the two known examples; it is not a universal relevance threshold. The second-stage Gemini relevance assessment checks whether the candidate passages directly address the failure type or subsystem and provide applicable troubleshooting guidance.

The relevance judge can still make mistakes. Evaluate additional relevant and unrelated incidents before treating the guard as reliable. If the relevance service fails, the API returns HTTP 502 and does not generate a diagnosis.

Evidence reference IDs are created by the backend from database primary keys. The LLM never creates identifiers or citations.

The report is validated using Pydantic structured output. The investigation prompt is bounded to at most 10 log excerpts and 5 runbook chunks, with a maximum generation output of 1,800 tokens.
