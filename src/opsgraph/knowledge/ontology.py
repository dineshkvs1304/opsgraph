"""OWL-compatible RDF enterprise ontology, serialization, and validation using RDFLib."""

from pathlib import Path

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import OWL, RDF, RDFS

OPS = Namespace("http://opsgraph.corp.example/ontology#")

ONTOLOGY_CLASSES = (
    "Employee",
    "Department",
    "Manager",
    "Device",
    "Ticket",
    "Issue",
    "Software",
    "Network",
    "Policy",
    "Resolution",
)

# Property name -> (expected domain class, expected range class or None for Literal)
ONTOLOGY_PROPERTIES: dict[str, tuple[str, str | None]] = {
    "worksIn": ("Employee", "Department"),
    "reportsTo": ("Employee", "Manager"),
    "ownsDevice": ("Employee", "Device"),
    "hasTicket": ("Employee", "Ticket"),
    "concernsIssue": ("Ticket", "Issue"),
    "requiresPolicy": ("Issue", "Policy"),
    "assignedTo": ("Ticket", "Employee"),
    "belongsToDepartment": ("Device", "Department"),
    "hasStatus": ("Ticket", None),
    "affectsDevice": ("Issue", "Device"),
}


def build_schema_graph() -> Graph:
    """Create an RDFLib graph containing the OpsGraph OWL classes and properties."""
    g = Graph()
    g.bind("ops", OPS)
    g.bind("owl", OWL)
    g.bind("rdfs", RDFS)

    for cls_name in ONTOLOGY_CLASSES:
        cls_uri = OPS[cls_name]
        g.add((cls_uri, RDF.type, OWL.Class))
        g.add((cls_uri, RDFS.label, Literal(cls_name)))

    # Manager is a subclass of Employee
    g.add((OPS.Manager, RDFS.subClassOf, OPS.Employee))

    for prop_name, (domain_cls, range_cls) in ONTOLOGY_PROPERTIES.items():
        prop_uri = OPS[prop_name]
        prop_type = OWL.ObjectProperty if range_cls is not None else OWL.DatatypeProperty
        g.add((prop_uri, RDF.type, prop_type))
        g.add((prop_uri, RDFS.domain, OPS[domain_cls]))
        if range_cls is not None:
            g.add((prop_uri, RDFS.range, OPS[range_cls]))

    return g


def build_enterprise_ontology() -> Graph:
    """Build the OpsGraph ontology populated with enterprise sample triples."""
    g = build_schema_graph()

    # Departments
    g.add((OPS["DEPT-ENG"], RDF.type, OPS.Department))
    g.add((OPS["DEPT-ENG"], RDFS.label, Literal("Engineering")))
    g.add((OPS["DEPT-IT"], RDF.type, OPS.Department))
    g.add((OPS["DEPT-IT"], RDFS.label, Literal("IT Operations")))

    # Employees & Managers
    g.add((OPS["EMP-1000"], RDF.type, OPS.Manager))
    g.add((OPS["EMP-1000"], RDF.type, OPS.Employee))
    g.add((OPS["EMP-1000"], RDFS.label, Literal("Priya Nair")))
    g.add((OPS["EMP-1000"], OPS.worksIn, OPS["DEPT-ENG"]))

    g.add((OPS["EMP-1001"], RDF.type, OPS.Employee))
    g.add((OPS["EMP-1001"], RDFS.label, Literal("Arjun Rao")))
    g.add((OPS["EMP-1001"], OPS.worksIn, OPS["DEPT-ENG"]))
    g.add((OPS["EMP-1001"], OPS.reportsTo, OPS["EMP-1000"]))

    g.add((OPS["EMP-1003"], RDF.type, OPS.Employee))
    g.add((OPS["EMP-1003"], RDFS.label, Literal("Rohan Verma")))
    g.add((OPS["EMP-1003"], OPS.worksIn, OPS["DEPT-IT"]))

    # Devices
    g.add((OPS["DEV-2001"], RDF.type, OPS.Device))
    g.add((OPS["DEV-2001"], RDFS.label, Literal("CORP-LAP-2001")))
    g.add((OPS["EMP-1001"], OPS.ownsDevice, OPS["DEV-2001"]))
    g.add((OPS["DEV-2001"], OPS.belongsToDepartment, OPS["DEPT-ENG"]))

    # Software, Network, Policies, Issues, Resolutions
    g.add((OPS["SW-VPN"], RDF.type, OPS.Software))
    g.add((OPS["SW-VPN"], RDFS.label, Literal("Corporate VPN Client")))
    g.add((OPS["NET-CORP"], RDF.type, OPS.Network))
    g.add((OPS["NET-CORP"], RDFS.label, Literal("Corp-Secure Network")))

    g.add((OPS["POL-VPN"], RDF.type, OPS.Policy))
    g.add((OPS["POL-VPN"], RDFS.label, Literal("Enterprise VPN Troubleshooting Policy")))
    g.add((OPS["POL-ESC"], RDF.type, OPS.Policy))
    g.add((OPS["POL-ESC"], RDFS.label, Literal("IT Support Escalation Policy")))

    g.add((OPS["ISS-VPN"], RDF.type, OPS.Issue))
    g.add((OPS["ISS-VPN"], RDFS.label, Literal("vpn")))
    g.add((OPS["ISS-VPN"], OPS.requiresPolicy, OPS["POL-VPN"]))
    g.add((OPS["ISS-VPN"], OPS.requiresPolicy, OPS["POL-ESC"]))
    g.add((OPS["ISS-VPN"], OPS.affectsDevice, OPS["DEV-2001"]))

    g.add((OPS["RES-VPN-CERT"], RDF.type, OPS.Resolution))
    g.add((OPS["RES-VPN-CERT"], RDFS.label, Literal("Renew Device VPN Certificate")))

    # Tickets
    g.add((OPS["TKT-5001"], RDF.type, OPS.Ticket))
    g.add((OPS["EMP-1001"], OPS.hasTicket, OPS["TKT-5001"]))
    g.add((OPS["TKT-5001"], OPS.concernsIssue, OPS["ISS-VPN"]))
    g.add((OPS["TKT-5001"], OPS.assignedTo, OPS["EMP-1003"]))
    g.add((OPS["TKT-5001"], OPS.hasStatus, Literal("open")))

    return g


def save_ontology(graph: Graph, path: Path) -> Path:
    """Serialize an RDFLib graph to Turtle (.ttl) format."""
    path.parent.mkdir(parents=True, exist_ok=True)
    graph.serialize(destination=str(path), format="turtle")
    return path


def load_ontology(path: Path) -> Graph:
    """Load an RDFLib graph from a Turtle (.ttl) file."""
    g = Graph()
    g.parse(str(path), format="turtle")
    return g


def validate_ontology(graph: Graph) -> list[str]:
    """Validate all OPS relationships against declared domain and range classes.

    Returns a list of violation messages (empty list means valid).
    """
    violations: list[str] = []

    for prop_name, (domain_cls, range_cls) in ONTOLOGY_PROPERTIES.items():
        prop_uri = OPS[prop_name]
        expected_domain = OPS[domain_cls]
        expected_range = OPS[range_cls] if range_cls is not None else None

        for subj, _pred, obj in graph.triples((None, prop_uri, None)):
            subj_types = set(graph.objects(subj, RDF.type))
            if expected_domain not in subj_types:
                violations.append(
                    f"Domain violation for '{prop_name}': subject '{subj}' "
                    f"is not of type '{domain_cls}'."
                )

            if expected_range is not None:
                if not isinstance(obj, URIRef):
                    violations.append(
                        f"Range violation for '{prop_name}': object '{obj}' must be a URI."
                    )
                else:
                    obj_types = set(graph.objects(obj, RDF.type))
                    if expected_range not in obj_types:
                        violations.append(
                            f"Range violation for '{prop_name}': object '{obj}' "
                            f"is not of type '{range_cls}'."
                        )

    return violations