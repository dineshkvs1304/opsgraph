"""Unit tests for embeddings, ChromaDB vector store, and RAG retrieval metrics."""

from pathlib import Path

from opsgraph.knowledge import (
    KnowledgeRetriever,
    evaluate_retrieval,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)


def test_incremental_ingestion_prevents_duplicates() -> None:
    retriever = KnowledgeRetriever(
        embedding_config="ngram_hash_256",
        chunk_strategy="section_aware",
        collection_name="test_dedup_collection",
    )
    first = retriever.ingest_directory(Path("data/documents"))
    second = retriever.ingest_directory(Path("data/documents"))

    assert first["added"] > 0
    assert first["skipped"] == 0
    assert second["added"] == 0
    assert second["skipped"] == first["added"]
    assert second["total"] == first["total"]


def test_semantic_search_and_metadata_filtering() -> None:
    retriever = KnowledgeRetriever(
        embedding_config="ngram_hash_256",
        chunk_strategy="section_aware",
        collection_name="test_filter_collection",
    )
    retriever.ingest_directory(Path("data/documents"))

    vpn_results = retriever.retrieve(
        "expired VPN certificate client meeting",
        top_k=3,
        category="vpn",
    )
    assert len(vpn_results) >= 1
    assert all(item.metadata["category"] == "vpn" for item in vpn_results)
    assert all(item.source_type == "rag" for item in vpn_results)


def test_empty_vector_store_returns_empty_list() -> None:
    retriever = KnowledgeRetriever(collection_name="test_empty_collection")
    assert retriever.retrieve("VPN broken") == []


def test_retrieval_metrics_and_evaluation() -> None:
    assert precision_at_k(["a", "b", "c"], {"a", "c"}, k=3) == 0.6667
    assert recall_at_k(["a", "b", "c"], {"a", "c"}, k=3) == 1.0
    assert reciprocal_rank(["b", "a", "c"], {"a"}) == 0.5

    retriever = KnowledgeRetriever(
        embedding_config="unigram_hash_128",
        chunk_strategy="fixed_size",
        collection_name="test_eval_collection",
    )
    retriever.ingest_directory(Path("data/documents"))
    report = evaluate_retrieval(
        retriever,
        [{"query": "reset SSO password MFA", "relevant_doc_ids": ["password_reset_procedure"]}],
        k=3,
    )
    assert report["recall_at_3"] == 1.0
    assert report["mrr"] > 0.0