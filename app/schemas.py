from typing import Any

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