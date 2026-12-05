"""Unit tests for document ingestion and dual chunking strategies."""

from pathlib import Path

from opsgraph.knowledge import (
    chunk_documents,
    chunk_fixed_size,
    chunk_section_aware,
    load_documents,
)


def test_load_all_eight_enterprise_documents() -> None:
    docs = load_documents(Path("data/documents"))
    assert len(docs) == 8
    doc_ids = {d.doc_id for d in docs}
    assert "vpn_troubleshooting_policy" in doc_ids
    assert "incident_priority_guidelines" in doc_ids

    vpn_doc = next(d for d in docs if d.doc_id == "vpn_troubleshooting_policy")
    assert vpn_doc.category == "vpn"
    assert vpn_doc.title == "Enterprise VPN Troubleshooting Policy"


def test_fixed_size_and_section_aware_chunking_produce_stable_ids() -> None:
    docs = load_documents(Path("data/documents"))
    vpn_doc = next(d for d in docs if d.doc_id == "vpn_troubleshooting_policy")

    fixed_first = chunk_fixed_size(vpn_doc, chunk_size=200, overlap=30)
    fixed_second = chunk_fixed_size(vpn_doc, chunk_size=200, overlap=30)
    assert len(fixed_first) >= 2
    assert [c.chunk_id for c in fixed_first] == [c.chunk_id for c in fixed_second]

    section_chunks = chunk_section_aware(vpn_doc)
    assert len(section_chunks) >= 3
    assert all(c.strategy == "section_aware" for c in section_chunks)
    assert all(c.metadata["category"] == "vpn" for c in section_chunks)


def test_chunk_documents_batch() -> None:
    docs = load_documents(Path("data/documents"))
    chunks = chunk_documents(docs, strategy="section_aware")
    assert len(chunks) > len(docs)
    assert len({c.chunk_id for c in chunks}) == len(chunks)