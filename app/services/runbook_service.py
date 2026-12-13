from pathlib import Path

from sqlalchemy.orm import Session

from app.database.models import RunbookChunk
from app.services.embedding_service import embed_document


RUNBOOK_DIR = Path(__file__).resolve().parents[2] / "runbooks"
MAX_CHUNK_CHARACTERS = 1000


def split_long_paragraph(paragraph):
    words = paragraph.split()
    chunks = []
    current = ""

    for word in words:
        candidate = f"{current} {word}".strip()

        if len(candidate) > MAX_CHUNK_CHARACTERS and current:
            chunks.append(current)
            current = word
        else:
            current = candidate

    if current:
        chunks.append(current)

    return chunks


def split_section_into_chunks(text):
    paragraphs = [
        paragraph.strip()
        for paragraph in text.split("\n\n")
        if paragraph.strip()
    ]

    chunks = []
    current = ""

    for paragraph in paragraphs:
        parts = split_long_paragraph(paragraph)

        for part in parts:
            candidate = f"{current}\n\n{part}".strip()

            if (
                len(candidate) > MAX_CHUNK_CHARACTERS
                and current
            ):
                chunks.append(current)
                current = part
            else:
                current = candidate

    if current:
        chunks.append(current)

    return chunks


def parse_runbook(markdown):
    lines = markdown.splitlines()

    title = "Untitled Runbook"
    sections = []

    current_section = "Overview"
    current_content = []

    for line in lines:
        if line.startswith("# "):
            title = line[2:].strip()

        elif line.startswith("## "):
            if current_content:
                sections.append({
                    "section": current_section,
                    "content": "\n".join(current_content).strip()
                })

            current_section = line[3:].strip()
            current_content = []

        else:
            current_content.append(line)

    if current_content:
        sections.append({
            "section": current_section,
            "content": "\n".join(current_content).strip()
        })

    return title, sections


def ingest_runbooks(db: Session):
    files = sorted(RUNBOOK_DIR.glob("*.md"))

    if len(files) != 3:
        raise RuntimeError(
            f"Expected exactly 3 runbooks, found {len(files)}"
        )

    total_chunks = 0

    try:
        for file_path in files:
            markdown = file_path.read_text(encoding="utf-8")

            title, sections = parse_runbook(markdown)

            if not sections:
                raise ValueError(
                    f"No sections found in {file_path.name}"
                )

            # Remove previous chunks for this runbook.
            db.query(RunbookChunk).filter(
                RunbookChunk.source_title == title
            ).delete(synchronize_session=False)

            for section_data in sections:
                chunks = split_section_into_chunks(
                    section_data["content"]
                )

                for chunk in chunks:
                    if not chunk.strip():
                        continue

                    embedding = embed_document(
                        content=chunk,
                        title=f"{title} - {section_data['section']}"
                    )

                    runbook_chunk = RunbookChunk(
                        source_title=title,
                        section=section_data["section"],
                        content=chunk,
                        embedding=embedding
                    )

                    db.add(runbook_chunk)
                    total_chunks += 1

        db.commit()

        return total_chunks

    except Exception:
        db.rollback()
        raise