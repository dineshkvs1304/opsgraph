"""Knowledge, tool execution, response, failure-handling, and evaluation nodes."""

import time
from collections.abc import Callable, Coroutine
from typing import Any

from opsgraph.agents.state import OpsGraphState
from opsgraph.api.schemas import (
    ActionType,
    EvidenceItem,
    ExecutionStepTrace,
    IssueCategory,
    ToolCallRecord,
    WorkflowStatus,
)
from opsgraph.tools import OpsGraphMCPClient


def _append_trace(
    state: OpsGraphState,
    node_name: str,
    start: float,
    details: dict[str, Any],
    status: str = "ok",
) -> list[ExecutionStepTrace]:
    trace = list(state.get("trace", []))
    trace.append(
        ExecutionStepTrace(
            node_name=node_name,
            status=status,
            duration_ms=round((time.perf_counter() - start) * 1000, 2),
            details=details,
        )
    )
    return trace


def retrieve_knowledge(state: OpsGraphState) -> OpsGraphState:
    """Retrieve relevant policy/runbook chunks (wired to ChromaDB RAG in Phase 7)."""
    start = time.perf_counter()
    existing = list(state.get("rag_evidence", []))
    trace = _append_trace(
        state,
        "retrieve_knowledge",
        start,
        {"evidence_count": len(existing)},
    )
    return {"rag_evidence": existing, "trace": trace}


def query_ontology(state: OpsGraphState) -> OpsGraphState:
    """Query enterprise RDF ontology facts (wired to RDFLib/SPARQL in Phase 8)."""
    start = time.perf_counter()
    existing = list(state.get("ontology_facts", []))
    trace = _append_trace(
        state,
        "query_ontology",
        start,
        {"fact_count": len(existing)},
    )
    return {"ontology_facts": existing, "trace": trace}


def make_execute_tools_node(
    mcp_client: OpsGraphMCPClient,
) -> Callable[[OpsGraphState], Coroutine[Any, Any, OpsGraphState]]:
    """Create an async LangGraph node that executes planned tools via MCP."""

    async def execute_tools(state: OpsGraphState) -> OpsGraphState:
        start = time.perf_counter()
        planned = state.get("planned_tools", [])
        records: list[ToolCallRecord] = []

        for item in planned:
            record = await mcp_client.call_tool(
                item["tool_name"],
                arguments=item.get("arguments", {}),
            )
            records.append(record)

        trace = _append_trace(
            state,
            "execute_tools",
            start,
            {
                "executed_count": len(records),
                "failed_count": sum(1 for r in records if not r.success),
            },
        )
        return {"tool_calls": records, "trace": trace}

    return execute_tools


def generate_response(state: OpsGraphState) -> OpsGraphState:
    """Generate an evidence-grounded response from tool outputs and retrieved evidence."""
    start = time.perf_counter()
    category = state.get("category", IssueCategory.UNKNOWN)
    action = state.get("action", ActionType.PROVIDE_GUIDANCE)
    tool_calls = state.get("tool_calls", [])
    rag_evidence: list[EvidenceItem] = state.get("rag_evidence", [])

    lines: list[str] = [
        f"Issue classified as '{category.value}' (action: {action.value})."
    ]

    for call in tool_calls:
        if not call.success or not call.result:
            continue
        if call.tool_name == "get_device_vpn_status" and call.result.get("found"):
            diagnosis = call.result.get("diagnosis", "")
            device_id = call.result.get("device_id", "unknown")
            lines.append(f"Device {device_id} VPN check: {diagnosis}")
        elif call.tool_name == "get_troubleshooting_steps" and call.result.get("found"):
            steps = call.result.get("steps", [])
            if steps:
                lines.append("Recommended steps:")
                for idx, step in enumerate(steps, start=1):
                    lines.append(f"{idx}. {step}")

    if rag_evidence:
        titles = ", ".join(item.title for item in rag_evidence[:3])
        lines.append(f"Referenced policies: {titles}.")

    response_text = "\n".join(lines)
    trace = _append_trace(
        state,
        "generate_response",
        start,
        {"provider_mode": "mock", "response_length": len(response_text)},
    )
    return {
        "status": WorkflowStatus.COMPLETED,
        "response_text": response_text,
        "provider_mode": "mock",
        "trace": trace,
    }


def request_clarification(state: OpsGraphState) -> OpsGraphState:
    """Ask the employee for missing context needed to diagnose the issue."""
    start = time.perf_counter()
    response_text = (
        "I need a bit more information to help you. "
        "Please provide your Employee ID (e.g., EMP-1001) or Device ID (e.g., DEV-2001) "
        "along with any error message you are seeing."
    )
    trace = _append_trace(state, "request_clarification", start, {"reason": "missing_context"})
    return {
        "status": WorkflowStatus.NEEDS_CLARIFICATION,
        "response_text": response_text,
        "provider_mode": "mock",
        "trace": trace,
    }


def handle_tool_failure(state: OpsGraphState) -> OpsGraphState:
    """Gracefully recover when one or more MCP tools fail."""
    start = time.perf_counter()
    failed = [c.tool_name for c in state.get("tool_calls", []) if not c.success]
    response_text = (
        "Some enterprise diagnostic tools were temporarily unavailable "
        f"({', '.join(failed)}). Your request has been flagged for manual IT review."
    )
    trace = _append_trace(
        state,
        "handle_tool_failure",
        start,
        {"failed_tools": failed},
        status="recovered",
    )
    return {
        "status": WorkflowStatus.FAILED,
        "response_text": response_text,
        "provider_mode": "mock",
        "trace": trace,
    }


def reject_out_of_scope(state: OpsGraphState) -> OpsGraphState:
    """Politely decline non-IT requests without invoking enterprise tools."""
    start = time.perf_counter()
    response_text = (
        "This request appears to be outside enterprise IT support scope. "
        "Please contact HR or Workplace Services for non-IT inquiries."
    )
    trace = _append_trace(state, "reject_out_of_scope", start, {"short_circuited": True})
    return {
        "action": ActionType.REJECT_OUT_OF_SCOPE,
        "status": WorkflowStatus.COMPLETED,
        "response_text": response_text,
        "provider_mode": "mock",
        "trace": trace,
    }


def evaluate_result(state: OpsGraphState) -> OpsGraphState:
    """Compute lightweight runtime evaluation metrics on the completed workflow."""
    start = time.perf_counter()
    tool_calls = state.get("tool_calls", [])
    total_tools = len(tool_calls)
    succeeded_tools = sum(1 for c in tool_calls if c.success)
    tool_success_rate = round(succeeded_tools / total_tools, 2) if total_tools > 0 else 1.0

    evaluation = {
        "completed": state.get("status") == WorkflowStatus.COMPLETED,
        "has_response": bool(state.get("response_text", "").strip()),
        "tool_count": total_tools,
        "tool_success_rate": tool_success_rate,
        "trace_steps": len(state.get("trace", [])) + 1,
    }
    trace = _append_trace(state, "evaluate_result", start, evaluation)
    return {"evaluation": evaluation, "trace": trace}