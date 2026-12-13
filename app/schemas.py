from typing import Any, Literal

from pydantic import BaseModel, Field


class UploadResponse(BaseModel):
    filename: str
    log_type: str
    total_lines: int
    parsed_lines: int
    invalid_lines_count: int
    saved_logs: int
    saved_incidents: int
    parsing_status: str
    message: str
    parsed_records: list[dict[str, Any]]
    invalid_lines: list[dict[str, Any]]
    incidents: list[dict[str, Any]]


class IncidentQuery(BaseModel):
    service: str
    level: str


class RunbookSearchRequest(BaseModel):
    query: str = Field(min_length=3, max_length=2000)
    top_k: int = Field(default=5, ge=3, le=5)


class RunbookSearchResult(BaseModel):
    id: int
    source_title: str
    section: str
    content: str
    similarity_score: float


class RunbookSearchResponse(BaseModel):
    query: str
    embedding_model: str
    embedding_dimensions: int
    results: list[RunbookSearchResult]


class PossibleCause(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    explanation: str = Field(min_length=10, max_length=1200)
    confidence: Literal["low", "medium", "high"]


class InvestigationDraft(BaseModel):
    summary: str = Field(min_length=10, max_length=2500)
    possible_causes: list[PossibleCause] = Field(default_factory=list, max_length=5)
    recommended_checks: list[str] = Field(default_factory=list, max_length=8)
    limitations: list[str] = Field(default_factory=list, max_length=8)


class RelevanceAssessment(BaseModel):
    relevant: bool
    rationale: str = Field(min_length=5, max_length=600)


class IncidentFacts(BaseModel):
    incident_id: str
    service: str | None = None
    severity: str
    message: str
    occurrence_count: int
    start_time: str
    end_time: str
    supporting_log_count: int


class EvidenceReference(BaseModel):
    reference_id: str
    source_type: Literal["log", "runbook_chunk"]
    database_id: int
    source_title: str
    section: str | None = None
    excerpt: str
    similarity_score: float | None = None


class RetrievalMetadata(BaseModel):
    chunks_considered: int
    relevant_chunks: int
    minimum_similarity_threshold: float
    top_similarity_score: float | None = None


class ToolExecutionTrace(BaseModel):
    tool_name: str
    executed_by: Literal["backend"]
    status: Literal["executed", "rejected"]
    returned_fields: list[str] = Field(default_factory=list)


class InvestigationReport(BaseModel):
    status: Literal["investigation_complete", "not_enough_evidence"]
    incident: IncidentFacts
    summary: str
    possible_causes: list[PossibleCause] = Field(default_factory=list)
    recommended_checks: list[str] = Field(default_factory=list)
    evidence_references: list[EvidenceReference] = Field(default_factory=list)
    retrieval: RetrievalMetadata
    limitations: list[str] = Field(default_factory=list)
    generation_model: str | None = None
    tool_execution: ToolExecutionTrace | None = None
