"""Run a 2x2 RAG retrieval experiment comparing chunking and embedding configs."""

from pathlib import Path
from typing import Any

from opsgraph.knowledge import ChunkStrategy, KnowledgeRetriever, evaluate_retrieval

BENCHMARK_QUERIES: list[dict[str, Any]] = [
    {
        "query": "My laptop VPN certificate expired before a client meeting",
        "relevant_doc_ids": ["vpn_troubleshooting_policy", "device_security_policy"],
    },
    {
        "query": "How do I reset my SSO password with MFA authenticator app?",
        "relevant_doc_ids": ["password_reset_procedure"],
    },
    {
        "query": "Laptop battery drains rapidly from 100% to 20%",
        "relevant_doc_ids": ["laptop_troubleshooting_manual"],
    },
    {
        "query": "When should an incident be escalated to IT Operations P1?",
        "relevant_doc_ids": ["it_support_escalation_policy", "incident_priority_guidelines"],
    },
    {
        "query": "How do I get manager approval for SIEM read-only access?",
        "relevant_doc_ids": ["employee_access_policy"],
    },
    {
        "query": "Corp-Secure Wi-Fi DNS flush troubleshooting",
        "relevant_doc_ids": ["network_troubleshooting"],
    },
]


def main() -> None:
    strategies: list[ChunkStrategy] = ["fixed_size", "section_aware"]
    embeddings = ["unigram_hash_128", "ngram_hash_256"]

    print("| Chunking | Embedding | Precision@3 | Recall@3 | MRR | Avg Latency (ms) |")
    print("| :--- | :--- | :---: | :---: | :---: | :---: |")

    for strategy in strategies:
        for emb in embeddings:
            retriever = KnowledgeRetriever(
                embedding_config=emb,
                chunk_strategy=strategy,
                collection_name=f"exp_{strategy}_{emb}",
                persist_dir=None,
            )
            retriever.ingest_directory(Path("data/documents"))
            metrics = evaluate_retrieval(retriever, BENCHMARK_QUERIES, k=3)
            print(
                f"| {strategy} | {emb} | {metrics['precision_at_3']:.4f} "
                f"| {metrics['recall_at_3']:.4f} | {metrics['mrr']:.4f} "
                f"| {metrics['avg_latency_ms']:.2f} |"
            )


if __name__ == "__main__":
    main()