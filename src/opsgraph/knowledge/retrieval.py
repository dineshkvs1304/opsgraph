"""High-level RAG retriever and retrieval evaluation metrics."""

import time
from pathlib import Path
from typing import Any

from opsgraph.api.schemas import EvidenceItem
from opsgraph.knowledge.chunking import ChunkStrategy, chunk_documents
from opsgraph.knowledge.embeddings import create_embedding_provider
from opsgraph.knowledge.ingestion import load_documents
from opsgraph.knowledge.vector_store import ChromaVectorStore


class KnowledgeRetriever:
    """End-to-end RAG retriever managing ingestion and semantic search."""

    def __init__(
        self,
        *,
        embedding_config: str = "ngram_hash_256",
        chunk_strategy: ChunkStrategy = "section_aware",
        collection_name: str = "opsgraph_knowledge",
        persist_dir: Path | None = None,
    ) -> None:
        self._chunk_strategy = chunk_strategy
        self._embedder = create_embedding_provider(embedding_config)
        self._store = ChromaVectorStore(
            embedding_provider=self._embedder,
            collection_name=collection_name,
            persist_dir=persist_dir,
        )

    def ingest_directory(self, documents_dir: Path) -> dict[str, int]:
        """Load, chunk, and incrementally index all documents in a directory."""
        docs = load_documents(documents_dir)
        chunks = chunk_documents(docs, strategy=self._chunk_strategy)
        return self._store.ingest_chunks(chunks)

    def retrieve(
        self,
        query: str,
        *,
        top_k: int = 3,
        category: str | None = None,
    ) -> list[EvidenceItem]:
        """Retrieve top-k attributed evidence items for a query."""
        return self._store.search(query, top_k=top_k, category=category)


def precision_at_k(retrieved_doc_ids: list[str], relevant_doc_ids: set[str], k: int) -> float:
    """Compute Precision@K over retrieved document IDs."""
    if k <= 0:
        return 0.0
    top = retrieved_doc_ids[:k]
    if not top:
        return 0.0
    hits = sum(1 for doc_id in top if doc_id in relevant_doc_ids)
    return round(hits / len(top), 4)


def recall_at_k(retrieved_doc_ids: list[str], relevant_doc_ids: set[str], k: int) -> float:
    """Compute Recall@K over retrieved document IDs."""
    if not relevant_doc_ids or k <= 0:
        return 0.0
    top = set(retrieved_doc_ids[:k])
    hits = len(top & relevant_doc_ids)
    return round(hits / len(relevant_doc_ids), 4)


def reciprocal_rank(retrieved_doc_ids: list[str], relevant_doc_ids: set[str]) -> float:
    """Compute Reciprocal Rank for a single query."""
    for idx, doc_id in enumerate(retrieved_doc_ids, start=1):
        if doc_id in relevant_doc_ids:
            return round(1.0 / idx, 4)
    return 0.0


def evaluate_retrieval(
    retriever: KnowledgeRetriever,
    queries: list[dict[str, Any]],
    *,
    k: int = 3,
) -> dict[str, float]:
    """Evaluate a retriever across labeled queries (Precision@K, Recall@K, MRR, latency)."""
    precisions: list[float] = []
    recalls: list[float] = []
    mrrs: list[float] = []
    latencies_ms: list[float] = []

    for item in queries:
        start = time.perf_counter()
        results = retriever.retrieve(str(item["query"]), top_k=k)
        latencies_ms.append((time.perf_counter() - start) * 1000)

        retrieved_doc_ids = [str(r.metadata.get("doc_id", "")) for r in results]
        relevant = set(item["relevant_doc_ids"])

        precisions.append(precision_at_k(retrieved_doc_ids, relevant, k))
        recalls.append(recall_at_k(retrieved_doc_ids, relevant, k))
        mrrs.append(reciprocal_rank(retrieved_doc_ids, relevant))

    n = max(1, len(queries))
    return {
        f"precision_at_{k}": round(sum(precisions) / n, 4),
        f"recall_at_{k}": round(sum(recalls) / n, 4),
        "mrr": round(sum(mrrs) / n, 4),
        "avg_latency_ms": round(sum(latencies_ms) / n, 2),
    }