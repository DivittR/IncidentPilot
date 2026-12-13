import os
from functools import lru_cache

from dotenv import load_dotenv
from google import genai
from google.genai import types


load_dotenv()

MODEL_NAME = os.getenv(
    "GEMINI_EMBEDDING_MODEL",
    "gemini-embedding-2"
)

EMBEDDING_DIMENSIONS = 768


@lru_cache(maxsize=1)
def get_client():
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is missing from the .env file"
        )

    return genai.Client(api_key=api_key)


def generate_embedding(text: str) -> list[float]:
    if not text or not text.strip():
        raise ValueError("Cannot generate an embedding for empty text")

    response = get_client().models.embed_content(
        model=MODEL_NAME,
        contents=text,
        config=types.EmbedContentConfig(
            output_dimensionality=EMBEDDING_DIMENSIONS
        )
    )

    if not response.embeddings:
        raise RuntimeError("Gemini returned no embedding")

    values = response.embeddings[0].values

    if len(values) != EMBEDDING_DIMENSIONS:
        raise ValueError(
            f"Expected {EMBEDDING_DIMENSIONS} dimensions, "
            f"received {len(values)}"
        )

    return [float(value) for value in values]


def embed_document(content: str, title: str) -> list[float]:
    prepared_text = (
        f"title: {title} | text: {content}"
    )

    return generate_embedding(prepared_text)


def embed_query(query: str) -> list[float]:
    prepared_query = (
        f"task: search result | query: {query}"
    )

    return generate_embedding(prepared_query)