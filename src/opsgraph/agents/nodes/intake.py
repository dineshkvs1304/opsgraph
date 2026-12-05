"""Request classification and entity extraction nodes for OpsGraph."""

import re
import time

from opsgraph.agents.state import OpsGraphState
from opsgraph.api.schemas import (
    ExecutionStepTrace,
    ExtractedEntities,
    IssueCategory,
    PriorityLevel,
)

_EMPLOYEE_RE = re.compile(r"\bEMP-\d{4}\b", re.IGNORECASE)
_DEVICE_RE = re.compile(r"\bDEV-\d{4}\b", re.IGNORECASE)
_TICKET_RE = re.compile(r"\bTKT-[A-Z0-9]{4,8}\b", re.IGNORECASE)
_URGENCY_RE = re.compile(
    r"\b(in \d+\s*(?:min|mins|minutes)|urgent|asap|immediately|client meeting|production down)\b",
    re.IGNORECASE,
)

_CATEGORY_KEYWORDS: list[tuple[IssueCategory, tuple[str, ...]]] = [
    (IssueCategory.VPN, ("vpn", "cisco", "anyconnect", "certificate", "tunnel")),
    (IssueCategory.PASSWORD, ("password", "locked out", "mfa", "sso", "reset login")),
    (IssueCategory.ACCESS, ("access", "permission", "role", "entitlement", "siem", "github")),
    (IssueCategory.NETWORK, ("wifi", "wi-fi", "ethernet", "dns", "internet", "network")),
    (IssueCategory.DEVICE, ("laptop", "battery", "screen", "keyboard", "hardware", "overheating")),
    (IssueCategory.SOFTWARE, ("install", "outlook", "slack", "teams", "zoom", "crash", "update")),
]

_OUT_OF_SCOPE_KEYWORDS = ("lunch", "cafeteria", "weather", "vacation", "payroll", "salary", "joke")


def classify_request(state: OpsGraphState) -> OpsGraphState:
    """Classify the IT request into a category and determine incident priority."""
    start = time.perf_counter()
    message = state.get("message", "")
    msg_lower = message.lower()

    category = IssueCategory.UNKNOWN
    if any(word in msg_lower for word in _OUT_OF_SCOPE_KEYWORDS):
        category = IssueCategory.OUT_OF_SCOPE
    else:
        for candidate, keywords in _CATEGORY_KEYWORDS:
            if any(kw in msg_lower for kw in keywords):
                category = candidate
                break

    if "production down" in msg_lower or "security breach" in msg_lower:
        priority = PriorityLevel.CRITICAL
    elif _URGENCY_RE.search(message) is not None:
        priority = PriorityLevel.HIGH
    elif category in {IssueCategory.VPN, IssueCategory.PASSWORD, IssueCategory.NETWORK}:
        priority = PriorityLevel.MEDIUM
    else:
        priority = PriorityLevel.LOW

    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    trace = list(state.get("trace", []))
    trace.append(
        ExecutionStepTrace(
            node_name="classify_request",
            status="ok",
            duration_ms=duration_ms,
            details={"category": category.value, "priority": priority.value},
        )
    )
    return {
        "category": category,
        "priority": priority,
        "trace": trace,
    }


def extract_entities(state: OpsGraphState) -> OpsGraphState:
    """Extract structured enterprise entities from the request message and metadata."""
    start = time.perf_counter()
    message = state.get("message", "")

    emp_match = _EMPLOYEE_RE.search(message)
    dev_match = _DEVICE_RE.search(message)
    tkt_match = _TICKET_RE.search(message)
    urg_match = _URGENCY_RE.search(message)

    employee_id = state.get("employee_id") or (emp_match.group(0).upper() if emp_match else None)
    device_id = dev_match.group(0).upper() if dev_match else None
    ticket_id = tkt_match.group(0).upper() if tkt_match else None
    urgency_cue = urg_match.group(0) if urg_match else None

    software_name = None
    for sw in ("VPN", "Outlook", "Slack", "Teams", "Zoom", "SIEM"):
        if sw.lower() in message.lower():
            software_name = sw
            break

    entities = ExtractedEntities(
        employee_id=employee_id,
        device_id=device_id,
        software_name=software_name,
        urgency_cue=urgency_cue,
        ticket_id=ticket_id,
    )

    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    trace = list(state.get("trace", []))
    trace.append(
        ExecutionStepTrace(
            node_name="extract_entities",
            status="ok",
            duration_ms=duration_ms,
            details=entities.model_dump(exclude_none=True),
        )
    )
    return {
        "entities": entities,
        "trace": trace,
    }