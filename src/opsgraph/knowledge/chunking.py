"""Document chunking strategies with deterministic chunk identifiers."""

import hashlib
import re
from typing import Literal

from pydantic import BaseModel, Field

from opsgraph.knowledge.ingestion import DocumentRecord

ChunkStrategy = Literal["fixed_size", "section_aware"]


class DocumentChunk(BaseModel):
    """A single indexed chunk derived from an enterprise document."""

    chunk_id: str
    doc_id: str
    title: str
    category: str
    strategy: ChunkStrategy
    chunk_index: int
    content: str
    metadata: dict[str, str] = Field(default_factory=dict)


def build_stable_chunk_id(
    doc_id: str,
    strategy: ChunkStrategy,
    chunk_index: int,
    content: str,
) -> str:
    """Create a deterministic SHA-256 chunk ID for duplicate-free ingestion."""
    digest = hashlib.sha256(
        f"{doc_id}|{strategy}|{chunk_index}|{content}".encode()
    ).hexdigest()[:16]
    return f"{doc_id}__{strategy}__{chunk_index}__{digest}"


def chunk_fixed_size(
    document: DocumentRecord,
    *,
    chunk_size: int = 350,
    overlap: int = 50,
) -> list[DocumentChunk]:
    """Split a document into overlapping fixed-size character windows."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be >= 0 and < chunk_size")

    text = document.content
    chunks: list[DocumentChunk] = []
    start = 0
    idx = 0
    step = chunk_size - overlap

    while start < len(text):
        segment = text[start : start + chunk_size].strip()
        if segment:
            chunk_id = build_stable_chunk_id(document.doc_id, "fixed_size", idx, segment)
            chunks.append(
                DocumentChunk(
                    chunk_id=chunk_id,
                    doc_id=document.doc_id,
                    title=document.title,
                    category=document.category,
                    strategy="fixed_size",
                    chunk_index=idx,
                    content=segment,
                    metadata={
                        **document.metadata,
                        "strategy": "fixed_size",
                        "chunk_index": str(idx),
                    },
                )
            )
            idx += 1
        start += step

    return chunks


def chunk_section_aware(document: DocumentRecord) -> list[DocumentChunk]:
    """Split a Markdown document along '##' section headings to preserve context."""
    sections = re.split(r"\n(?=## )", document.content)
    chunks: list[DocumentChunk] = []

    for idx, raw_section in enumerate(sections):
        segment = raw_section.strip()
        if not segment:
            continue
        chunk_id = build_stable_chunk_id(document.doc_id, "section_aware", idx, segment)
        chunks.append(
            DocumentChunk(
                chunk_id=chunk_id,
                doc_id=document.doc_id,
                title=document.title,
                category=document.category,
                strategy="section_aware",
                chunk_index=idx,
                content=segment,
                metadata={
                    **document.metadata,
                    "strategy": "section_aware",
                    "chunk_index": str(idx),
                },
            )
        )
    return chunks


def chunk_documents(
    documents: list[DocumentRecord],
    *,
    strategy: ChunkStrategy = "section_aware",
    chunk_size: int = 350,
    overlap: int = 50,
) -> list[DocumentChunk]:
    """Chunk a list of documents using the selected strategy."""
    all_chunks: list[DocumentChunk] = []
    for doc in documents:
        if strategy == "fixed_size":
            all_chunks.extend(chunk_fixed_size(doc, chunk_size=chunk_size, overlap=overlap))
        else:
            all_chunks.extend(chunk_section_aware(doc))
    return all_chunks