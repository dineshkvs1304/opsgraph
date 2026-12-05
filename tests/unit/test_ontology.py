"""Unit tests for the OpsGraph RDF/OWL ontology, SPARQL queries, and validation."""

from pathlib import Path

from rdflib import RDF

from opsgraph.knowledge.ontology import (
    OPS,
    build_enterprise_ontology,
    load_ontology,
    save_ontology,
    validate_ontology,
)
from opsgraph.knowledge.ontology_queries import (
    query_employee_context,
    query_ontology_evidence,
    query_policies_for_issue,
)


def test_enterprise_ontology_is_valid_and_serializable(tmp_path: Path) -> None:
    graph = build_enterprise_ontology()
    assert validate_ontology(graph) == []

    ttl_path = save_ontology(graph, tmp_path / "enterprise.ttl")
    reloaded = load_ontology(ttl_path)
    assert len(reloaded) == len(graph)
    assert validate_ontology(reloaded) == []


def test_invalid_relationship_detection() -> None:
    graph = build_enterprise_ontology()
    # Invalid: a Device cannot reportTo a Department
    graph.add((OPS["DEV-2001"], OPS.reportsTo, OPS["DEPT-ENG"]))

    violations = validate_ontology(graph)
    assert len(violations) >= 2
    assert any("Domain violation for 'reportsTo'" in v for v in violations)
    assert any("Range violation for 'reportsTo'" in v for v in violations)

    # Invalid: a Ticket cannot own a Device
    graph.add((OPS["TKT-9999"], RDF.type, OPS.Ticket))
    graph.add((OPS["TKT-9999"], OPS.ownsDevice, OPS["DEV-2001"]))
    violations_after = validate_ontology(graph)
    assert any("Domain violation for 'ownsDevice'" in v for v in violations_after)


def test_sparql_queries_and_evidence_conversion() -> None:
    graph = build_enterprise_ontology()

    policies = query_policies_for_issue(graph, "vpn")
    policy_labels = {p["policy_label"] for p in policies}
    assert "Enterprise VPN Troubleshooting Policy" in policy_labels
    assert "IT Support Escalation Policy" in policy_labels

    ctx = query_employee_context(graph, "EMP-1001")
    assert ctx["found"] is True
    assert ctx["department"] == "Engineering"
    assert ctx["manager"] == "Priya Nair"
    assert "CORP-LAP-2001" in ctx["devices"]

    evidence = query_ontology_evidence(graph, issue_category="vpn", employee_id="EMP-1001")
    assert len(evidence) == 3
    assert all(item.source_type == "ontology" for item in evidence)