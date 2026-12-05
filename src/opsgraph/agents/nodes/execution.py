"""Knowledge, ontology, tool execution, response, failure-handling, and evaluation nodes."""

import time
from collections.abc import Callable, Coroutine
from typing import Any

from rdflib import Graph

from opsgraph.agents.state import OpsGraphState
from opsgraph.api.schemas import (
    ActionType,
    ExecutionStepTrace,
    ExtractedEntities,
    IssueCategory,
    PriorityLevel,
    ToolCallRecord,
    WorkflowStatus,
)
from opsgraph.knowledge import KnowledgeRetriever
from opsgraph.knowledge.ontology_queries import query_ontology_evidence
from opsgraph.providers import LLMProvider, MockLLMProvider, ProviderError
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


def make_retrieve_knowledge_node(
    retriever: KnowledgeRetriever | None = None,
) -> Callable[[OpsGraphState], OpsGraphState]:
    """Create a LangGraph node that queries ChromaDB RAG for policy evidence."""

    def retrieve_knowledge(state: OpsGraphState) -> OpsGraphState:
        start = time.perf_counter()
        if retriever is None:
            existing = list(state.get("rag_evidence", []))
            trace = _append_trace(
                state, "retrieve_knowledge", start, {"evidence_count": len(existing)}
            )
            return {"rag_evidence": existing, "trace": trace}

        message = state.get("message", "")
        category = state.get("category", IssueCategory.UNKNOWN)
        cat_filter = (
            category.value
            if category not in {IssueCategory.UNKNOWN, IssueCategory.OUT_OF_SCOPE}
            else None
        )
        results = retriever.retrieve(message, top_k=3, category=cat_filter)
        if not results and cat_filter is not None:
            results = retriever.retrieve(message, top_k=3, category=None)

        trace = _append_trace(
            state,
            "retrieve_knowledge",
            start,
            {"evidence_count": len(results), "category_filter": cat_filter},
        )
        return {"rag_evidence": results, "trace": trace}

    return retrieve_knowledge


def make_query_ontology_node(
    ontology_graph: Graph | None = None,
) -> Callable[[OpsGraphState], OpsGraphState]:
    """Create a LangGraph node that queries the enterprise RDF ontology via SPARQL."""

    def query_ontology(state: OpsGraphState) -> OpsGraphState:
        start = time.perf_counter()
        if ontology_graph is None:
            existing = list(state.get("ontology_facts", []))
            trace = _append_trace(state, "query_ontology", start, {"fact_count": len(existing)})
            return {"ontology_facts": existing, "trace": trace}

        category = state.get("category", IssueCategory.UNKNOWN)
        entities = state.get("entities", ExtractedEntities())
        facts = query_ontology_evidence(
            ontology_graph,
            issue_category=category.value,
            employee_id=entities.employee_id,
        )
        trace = _append_trace(state, "query_ontology", start, {"fact_count": len(facts)})
        return {"ontology_facts": facts, "trace": trace}

    return query_ontology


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


def make_generate_response_node(
    provider: LLMProvider | None = None,
) -> Callable[[OpsGraphState], OpsGraphState]:
    """Create a LangGraph node that generates an evidence-grounded response."""
    active_provider: LLMProvider = provider or MockLLMProvider()

    def generate_response(state: OpsGraphState) -> OpsGraphState:
        start = time.perf_counter()
        category = state.get("category", IssueCategory.UNKNOWN)
        priority = state.get("priority", PriorityLevel.MEDIUM)
        action = state.get("action", ActionType.PROVIDE_GUIDANCE)
        evidence = list(state.get("rag_evidence", [])) + list(state.get("ontology_facts", []))
        tool_calls = state.get("tool_calls", [])

        try:
            llm_resp = active_provider.generate_grounded_response(
                message=state.get("message", ""),
                category=category.value,
                priority=priority.value,
                action=action.value,
                evidence=evidence,
                tool_calls=tool_calls,
            )
            trace = _append_trace(
                state,
                "generate_response",
                start,
                {
                    "provider_mode": llm_resp.provider_mode,
                    "model_name": llm_resp.model_name,
                    "response_length": len(llm_resp.content),
                },
            )
            return {
                "status": WorkflowStatus.COMPLETED,
                "response_text": llm_resp.content,
                "provider_mode": llm_resp.provider_mode,
                "trace": trace,
            }
        except ProviderError as exc:
            trace = _append_trace(
                state, "generate_response", start, {"error": str(exc)}, status="error"
            )
            return {
                "status": WorkflowStatus.FAILED,
                "response_text": f"Response generation failed: {exc}",
                "provider_mode": active_provider.provider_mode,
                "trace": trace,
            }

    return generate_response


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
        "evidence_count": len(state.get("rag_evidence", []))
        + len(state.get("ontology_facts", [])),
        "trace_steps": len(state.get("trace", [])) + 1,
    }
    trace = _append_trace(state, "evaluate_result", start, evaluation)
    return {"evaluation": evaluation, "trace": trace}