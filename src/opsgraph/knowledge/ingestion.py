"""Enterprise document loading, cleaning, and metadata extraction."""

import re
from pathlib import Path

from pydantic import BaseModel, Field


class DocumentRecord(BaseModel):
    """A cleaned enterprise document with preserved metadata."""

    doc_id: str
    title: str
    category: str
    source_path: str
    content: str
    metadata: dict[str, str] = Field(default_factory=dict)


def clean_text(raw_text: str) -> str:
    """Normalize line endings and collapse excessive blank lines."""
    normalized = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()


def _extract_title(text: str, fallback: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip()
    return fallback


def _extract_category(text: str) -> str:
    for line in text.splitlines()[:10]:
        if line.lower().startswith("category:"):
            return line.split(":", 1)[1].strip().lower()
    return "general"


def load_documents(directory: Path) -> list[DocumentRecord]:
    """Load and clean all Markdown and text documents from a directory."""
    if not directory.exists():
        raise FileNotFoundError(f"Document directory not found: {directory}")

    records: list[DocumentRecord] = []
    for path in sorted(directory.iterdir()):
        if path.suffix.lower() not in {".md", ".txt"} or not path.is_file():
            continue
        raw = path.read_text(encoding="utf-8")
        cleaned = clean_text(raw)
        doc_id = path.stem
        title = _extract_title(cleaned, fallback=doc_id.replace("_", " ").title())
        category = _extract_category(cleaned)
        records.append(
            DocumentRecord(
                doc_id=doc_id,
                title=title,
                category=category,
                source_path=path.as_posix(),
                content=cleaned,
                metadata={
                    "doc_id": doc_id,
                    "title": title,
                    "category": category,
                    "source_path": path.as_posix(),
                },
            )
        )
    return records