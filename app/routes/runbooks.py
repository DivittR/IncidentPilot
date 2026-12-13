from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.database.models import RunbookChunk

from app.schemas import (
    RunbookSearchRequest,
    RunbookSearchResponse,
    RunbookSearchResult
)

from app.services.embedding_service import (
    embed_query,
    MODEL_NAME,
    EMBEDDING_DIMENSIONS
)


router = APIRouter()


@router.post(
    "/search",
    response_model=RunbookSearchResponse
)
def search_runbooks(
    request: RunbookSearchRequest,
    db: Session = Depends(get_db)
):
    # Convert the question into a Gemini embedding.
    try:
        query_embedding = embed_query(request.query)

    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail=(
                "Gemini embedding request failed. "
                "Check the API key, model and network connection."
            )
        ) from error

    # Calculate cosine distance between query and stored chunks.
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
        .limit(request.top_k)
        .all()
    )

    results = []

    for chunk, distance in matches:
        results.append(
            RunbookSearchResult(
                id=chunk.id,
                source_title=chunk.source_title,
                section=chunk.section,
                content=chunk.content,
                similarity_score=round(1 - float(distance), 4)
            )
        )

    return RunbookSearchResponse(
        query=request.query,
        embedding_model=MODEL_NAME,
        embedding_dimensions=EMBEDDING_DIMENSIONS,
        results=results
    )