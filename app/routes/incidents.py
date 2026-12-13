import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.database.models import Incident, RunbookChunk
from app.schemas import (
    IncidentQuery,
    IncidentFacts,
    EvidenceReference,
    RetrievalMetadata,
    InvestigationReport
)
from app.services.embedding_service import embed_query
from app.services.investigation_service import (
    assess_runbook_relevance,
    generate_investigation_draft,
    GENERATION_MODEL
)


router = APIRouter()
logger = logging.getLogger(__name__)

TOP_K = 5

# Empirical pre-filter based on the two current test cases:
# payment incident top scores: approximately 0.73-0.80
# unrelated satellite incident top score: 0.6456
# This is a prototype heuristic, not a universal relevance boundary.
MINIMUM_SIMILARITY = 0.70

MAX_LOG_REFERENCES = 10


@router.post("/search")
def search_incidents(query: IncidentQuery):
    return {
        "service": query.service,
        "level": query.level,
        "message": "Incident search request received"
    }


@router.post(
    "/{incident_id}/investigate",
    response_model=InvestigationReport
)
def investigate_incident(
    incident_id: str,
    db: Session = Depends(get_db)
):
    incident = (
        db.query(Incident)
        .filter(Incident.incident_id == incident_id)
        .first()
    )

    if incident is None:
        raise HTTPException(
            status_code=404,
            detail=f"Incident '{incident_id}' was not found"
        )

    linked_logs = [
        link.log
        for link in incident.log_links
        if link.log is not None
    ]
    linked_logs.sort(
        key=lambda item: (
            item.timestamp is None,
            item.timestamp.isoformat() if item.timestamp else ""
        )
    )

    incident_facts = {
        "incident_id": incident.incident_id,
        "service": incident.service,
        "severity": incident.severity,
        "message": incident.message,
        "occurrence_count": incident.occurrence_count,
        "start_time": incident.start_time.isoformat(),
        "end_time": incident.end_time.isoformat(),
        "supporting_log_count": len(linked_logs)
    }

    safe_log_context = [
        {
            "timestamp": log.timestamp.isoformat() if log.timestamp else None,
            "service": log.service,
            "severity": log.severity,
            "message": log.message
        }
        for log in linked_logs[:MAX_LOG_REFERENCES]
    ]

    query_parts = [
        f"Service: {incident.service or 'unknown'}",
        f"Severity: {incident.severity}",
        f"Incident: {incident.message}",
        f"Occurrences: {incident.occurrence_count}"
    ]
    query_parts.extend(
        f"Log: {log.severity} {log.service or ''} {log.message}"
        for log in linked_logs[:MAX_LOG_REFERENCES]
    )
    retrieval_query = "\\n".join(query_parts)

    try:
        query_embedding = embed_query(retrieval_query)
    except Exception as error:
        logger.exception(
            "Embedding generation failed for incident %s",
            incident_id
        )
        raise HTTPException(
            status_code=502,
            detail="Could not generate the incident retrieval embedding"
        ) from error

    distance_expression = RunbookChunk.embedding.cosine_distance(
        query_embedding
    )

    matches = (
        db.query(
            RunbookChunk,
            distance_expression.label("distance")
        )
        .filter(RunbookChunk.embedding.is_not(None))
        .order_by(distance_expression)
        .limit(TOP_K)
        .all()
    )

    scored_chunks = []
    for chunk, distance in matches:
        score = round(1.0 - float(distance), 4)
        scored_chunks.append({
            "id": chunk.id,
            "source_title": chunk.source_title,
            "section": chunk.section,
            "content": chunk.content,
            "similarity_score": score
        })

    # First-stage vector-similarity filter.
    candidate_chunks = [
        item for item in scored_chunks
        if item["similarity_score"] >= MINIMUM_SIMILARITY
    ]

    top_score = (
        scored_chunks[0]["similarity_score"]
        if scored_chunks else None
    )

    retrieval_metadata = RetrievalMetadata(
        chunks_considered=len(scored_chunks),
        relevant_chunks=0,
        minimum_similarity_threshold=MINIMUM_SIMILARITY,
        top_similarity_score=top_score
    )

    log_references = [
        EvidenceReference(
            reference_id=f"LOG-{log.id}",
            source_type="log",
            database_id=log.id,
            source_title=(
                f"Log entry {log.line_id} "
                f"({log.service or 'unknown service'})"
            ),
            excerpt=log.message[:500]
        )
        for log in linked_logs[:MAX_LOG_REFERENCES]
    ]

    facts_response = IncidentFacts(**incident_facts)

    def insufficient_evidence_report(reason: str):
        retrieval_metadata.relevant_chunks = 0

        return InvestigationReport(
            status="not_enough_evidence",
            incident=facts_response,
            summary=(
                "Not enough directly relevant runbook evidence was "
                "validated to produce a grounded investigation. The "
                "incident facts and linked logs are available for review."
            ),
            possible_causes=[],
            recommended_checks=[],
            evidence_references=log_references,
            retrieval=retrieval_metadata,
            limitations=[
                reason,
                "No root cause is confirmed by this response.",
                "The system deliberately did not generate a diagnosis "
                "because the retrieved runbook evidence was insufficient."
            ],
            generation_model=None
        )

    if not candidate_chunks:
        return insufficient_evidence_report(
            "No retrieved runbook chunk met the preliminary cosine "
            f"similarity threshold of {MINIMUM_SIMILARITY:.2f}."
        )

    # Second-stage semantic relevance validation.
    try:
        relevance = assess_runbook_relevance(
            incident_facts=incident_facts,
            linked_logs=safe_log_context,
            runbook_evidence=candidate_chunks
        )
    except Exception as error:
        logger.exception(
            "Runbook relevance validation failed for incident %s",
            incident_id
        )
        # Fail closed: an unavailable relevance judge must not be treated
        # as permission to produce an AI diagnosis.
        raise HTTPException(
            status_code=502,
            detail=(
                "Runbook relevance validation failed. "
                "No investigation report was generated."
            )
        ) from error

    if not relevance.relevant:
        return insufficient_evidence_report(
            "The semantic relevance check judged the retrieved runbook "
            "passages as not directly applicable: "
            + relevance.rationale
        )

    retrieval_metadata.relevant_chunks = len(candidate_chunks)

    runbook_references = [
        EvidenceReference(
            reference_id=f"RUNBOOK-{chunk['id']}",
            source_type="runbook_chunk",
            database_id=chunk["id"],
            source_title=chunk["source_title"],
            section=chunk["section"],
            excerpt=chunk["content"][:800],
            similarity_score=chunk["similarity_score"]
        )
        for chunk in candidate_chunks
    ]

    try:
        draft = generate_investigation_draft(
            incident_facts=incident_facts,
            linked_logs=safe_log_context,
            runbook_evidence=candidate_chunks
        )
    except Exception as error:
        logger.exception(
            "Gemini investigation generation failed for incident %s",
            incident_id
        )
        raise HTTPException(
            status_code=502,
            detail=(
                "The investigation model failed to produce a valid "
                "structured report. Check the server logs."
            )
        ) from error

    limitations = list(draft.limitations)
    limitations.append(
        "Possible causes are hypotheses based on the incident and "
        "retrieved evidence, not confirmed root causes."
    )
    limitations.append(
        "Relevance validation uses an LLM judgment and a prototype "
        "similarity threshold; it is not a guarantee of correctness."
    )

    if not linked_logs:
        limitations.append(
            "No supporting log rows are linked to this incident."
        )

    return InvestigationReport(
        status="investigation_complete",
        incident=facts_response,
        summary=draft.summary,
        possible_causes=draft.possible_causes,
        recommended_checks=draft.recommended_checks,
        evidence_references=log_references + runbook_references,
        retrieval=retrieval_metadata,
        limitations=limitations[:10],
        generation_model=GENERATION_MODEL
    )
