"""Knowledge ingestion, chunking, embeddings, ChromaDB retrieval, and metrics."""

from opsgraph.knowledge.chunking import (
    ChunkStrategy,
    DocumentChunk,
    build_stable_chunk_id,
    chunk_documents,
    chunk_fixed_size,
    chunk_section_aware,
)
from opsgraph.knowledge.embeddings import (
    EmbeddingProvider,
    HashingEmbeddingProvider,
    create_embedding_provider,
)
from opsgraph.knowledge.ingestion import DocumentRecord, clean_text, load_documents
from opsgraph.knowledge.retrieval import (
    KnowledgeRetriever,
    evaluate_retrieval,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)
from opsgraph.knowledge.vector_store import ChromaVectorStore

__all__ = [
    "ChromaVectorStore",
    "ChunkStrategy",
    "DocumentChunk",
    "DocumentRecord",
    "EmbeddingProvider",
    "HashingEmbeddingProvider",
    "KnowledgeRetriever",
    "build_stable_chunk_id",
    "chunk_documents",
    "chunk_fixed_size",
    "chunk_section_aware",
    "clean_text",
    "create_embedding_provider",
    "evaluate_retrieval",
    "load_documents",
    "precision_at_k",
    "recall_at_k",
    "reciprocal_rank",
]