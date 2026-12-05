"""ChromaDB vector store wrapper with incremental ingestion and metadata filtering."""

from pathlib import Path
from typing import Any, cast

import chromadb

from opsgraph.api.schemas import EvidenceItem
from opsgraph.knowledge.chunking import DocumentChunk
from opsgraph.knowledge.embeddings import EmbeddingProvider


class ChromaVectorStore:
    """ChromaDB-backed vector store for OpsGraph enterprise knowledge chunks."""

    def __init__(
        self,
        *,
        embedding_provider: EmbeddingProvider,
        collection_name: str = "opsgraph_knowledge",
        persist_dir: Path | None = None,
    ) -> None:
        self._embedder = embedding_provider
        self._collection_name = collection_name

        if persist_dir is not None:
            persist_dir.mkdir(parents=True, exist_ok=True)
            self._client: Any = chromadb.PersistentClient(path=str(persist_dir))
        else:
            self._client = chromadb.EphemeralClient()

        self._collection: Any = self._client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def count(self) -> int:
        """Return total number of indexed chunks in the collection."""
        return int(self._collection.count())

    def ingest_chunks(self, chunks: list[DocumentChunk]) -> dict[str, int]:
        """Incrementally ingest chunks, skipping any chunk_id already indexed."""
        if not chunks:
            return {"added": 0, "skipped": 0, "total": self.count()}

        existing_ids: set[str] = set()
        if self.count() > 0:
            existing = self._collection.get(include=[])
            existing_ids = set(existing.get("ids", []))

        new_chunks = [c for c in chunks if c.chunk_id not in existing_ids]
        skipped = len(chunks) - len(new_chunks)

        if new_chunks:
            texts = [c.content for c in new_chunks]
            embeddings = self._embedder.embed_texts(texts)
            self._collection.add(
                ids=[c.chunk_id for c in new_chunks],
                documents=texts,
                embeddings=embeddings,
                metadatas=[dict(c.metadata) for c in new_chunks],
            )

        return {"added": len(new_chunks), "skipped": skipped, "total": self.count()}

    def search(
        self,
        query: str,
        *,
        top_k: int = 3,
        category: str | None = None,
    ) -> list[EvidenceItem]:
        """Run semantic top-k retrieval with optional category metadata filtering."""
        total = self.count()
        if total == 0:
            return []

        query_embedding = self._embedder.embed_query(query)
        where_filter: dict[str, Any] | None = {"category": category} if category else None

        n_results = min(top_k, total)
        raw = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )

        ids = cast(list[str], raw.get("ids", [[]])[0])
        docs = cast(list[str], raw.get("documents", [[]])[0])
        metadatas = cast(list[dict[str, Any]], raw.get("metadatas", [[]])[0])
        distances = cast(list[float], raw.get("distances", [[]])[0])

        items: list[EvidenceItem] = []
        for chunk_id, doc_text, meta, dist in zip(ids, docs, metadatas, distances, strict=True):
            # Convert cosine distance [0, 2] into bounded similarity score [0, 1]
            score = round(max(0.0, min(1.0, 1.0 - (dist / 2.0))), 4)
            items.append(
                EvidenceItem(
                    source_type="rag",
                    source_id=chunk_id,
                    title=str(meta.get("title", meta.get("doc_id", "Enterprise Policy"))),
                    content=doc_text,
                    score=score,
                    metadata=meta,
                )
            )
        return items