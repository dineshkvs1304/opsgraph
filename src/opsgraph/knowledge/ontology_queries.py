"""SPARQL query helpers for the OpsGraph enterprise RDF ontology."""

from typing import Any

from rdflib import Graph, Literal

from opsgraph.api.schemas import EvidenceItem


def query_policies_for_issue(graph: Graph, issue_label: str) -> list[dict[str, str]]:
    """Run a SPARQL query to find all policies required for an issue category."""
    sparql = """
    PREFIX ops: <http://opsgraph.corp.example/ontology#>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

    SELECT ?issue ?policy ?policyLabel
    WHERE {
        ?issue a ops:Issue ;
               rdfs:label ?issueLabel ;
               ops:requiresPolicy ?policy .
        ?policy rdfs:label ?policyLabel .
        FILTER (LCASE(STR(?issueLabel)) = LCASE(STR(?target)))
    }
    """
    rows: list[Any] = list(graph.query(sparql, initBindings={"target": Literal(issue_label)}))
    return [
        {
            "issue_uri": str(row[0]),
            "policy_uri": str(row[1]),
            "policy_label": str(row[2]),
        }
        for row in rows
    ]


def query_employee_context(graph: Graph, employee_id: str) -> dict[str, Any]:
    """Run a SPARQL query to retrieve an employee's department, manager, and devices."""
    sparql = """
    PREFIX ops: <http://opsgraph.corp.example/ontology#>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

    SELECT ?empLabel ?deptLabel ?mgrLabel ?deviceLabel
    WHERE {
        BIND(IRI(CONCAT("http://opsgraph.corp.example/ontology#", STR(?empId))) AS ?emp)
        ?emp a ops:Employee ;
             rdfs:label ?empLabel .
        OPTIONAL { ?emp ops:worksIn ?dept . ?dept rdfs:label ?deptLabel . }
        OPTIONAL { ?emp ops:reportsTo ?mgr . ?mgr rdfs:label ?mgrLabel . }
        OPTIONAL { ?emp ops:ownsDevice ?dev . ?dev rdfs:label ?deviceLabel . }
    }
    """
    rows: list[Any] = list(graph.query(sparql, initBindings={"empId": Literal(employee_id)}))
    if not rows:
        return {"found": False, "employee_id": employee_id}

    first = rows[0]
    devices = sorted({str(r[3]) for r in rows if r[3] is not None})
    return {
        "found": True,
        "employee_id": employee_id,
        "full_name": str(first[0]),
        "department": str(first[1]) if first[1] is not None else None,
        "manager": str(first[2]) if first[2] is not None else None,
        "devices": devices,
    }


def query_ontology_evidence(
    graph: Graph,
    *,
    issue_category: str,
    employee_id: str | None = None,
) -> list[EvidenceItem]:
    """Convert SPARQL ontology results into attributed EvidenceItem records."""
    evidence: list[EvidenceItem] = []

    for policy in query_policies_for_issue(graph, issue_category):
        evidence.append(
            EvidenceItem(
                source_type="ontology",
                source_id=policy["policy_uri"],
                title=policy["policy_label"],
                content=(
                    f"Ontology rule: issue '{issue_category}' requires "
                    f"{policy['policy_label']}."
                ),
                score=1.0,
                metadata={"issue_uri": policy["issue_uri"]},
            )
        )

    if employee_id:
        ctx = query_employee_context(graph, employee_id)
        if ctx.get("found"):
            evidence.append(
                EvidenceItem(
                    source_type="ontology",
                    source_id=f"http://opsgraph.corp.example/ontology#{employee_id}",
                    title=f"Enterprise Graph: {ctx['full_name']}",
                    content=(
                        f"Employee {ctx['full_name']} works in {ctx['department']}, "
                        f"reports to {ctx['manager']}, owns devices {ctx['devices']}."
                    ),
                    score=1.0,
                    metadata={"employee_id": employee_id},
                )
            )

    return evidence