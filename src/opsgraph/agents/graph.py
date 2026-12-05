"""Compiled LangGraph workflow orchestrator for OpsGraph."""

from typing import Any
from uuid import uuid4

from langgraph.graph import END, START, StateGraph
from rdflib import Graph

from opsgraph.agents.nodes.execution import (
    evaluate_result,
    handle_tool_failure,
    make_execute_tools_node,
    make_generate_response_node,
    make_query_ontology_node,
    make_retrieve_knowledge_node,
    reject_out_of_scope,
    request_clarification,
)
from opsgraph.agents.nodes.intake import classify_request, extract_entities
from opsgraph.agents.nodes.planning import decide_next_action, plan_tools
from opsgraph.agents.routing import route_after_classification, route_after_decision
from opsgraph.agents.state import OpsGraphState
from opsgraph.api.schemas import (
    ActionType,
    ExtractedEntities,
    IssueCategory,
    PriorityLevel,
    SupportRequestCreate,
    SupportRequestResponse,
    WorkflowStatus,
)
from opsgraph.knowledge import KnowledgeRetriever
from opsgraph.providers import LLMProvider, create_llm_provider
from opsgraph.tools import OpsGraphMCPClient


def build_opsgraph_workflow(
    *,
    mcp_client: OpsGraphMCPClient | None = None,
    retriever: KnowledgeRetriever | None = None,
    ontology_graph: Graph | None = None,
    llm_provider: LLMProvider | None = None,
) -> Any:
    """Build and compile the OpsGraph LangGraph StateGraph."""
    client = mcp_client or OpsGraphMCPClient()
    provider = llm_provider or create_llm_provider()
    graph = StateGraph(OpsGraphState)

    graph.add_node("classify_request", classify_request)
    graph.add_node("extract_entities", extract_entities)
    # LangGraph's add_node stubs infer Never for factory-returned callables in mypy
    graph.add_node(
        "retrieve_knowledge", make_retrieve_knowledge_node(retriever)  # type: ignore[arg-type]
    )
    graph.add_node(
        "query_ontology", make_query_ontology_node(ontology_graph)  # type: ignore[arg-type]
    )
    graph.add_node("plan_tools", plan_tools)
    graph.add_node("execute_tools", make_execute_tools_node(client))  # type: ignore[arg-type]
    graph.add_node("decide_next_action", decide_next_action)
    graph.add_node(
        "generate_response", make_generate_response_node(provider)  # type: ignore[arg-type]
    )
    graph.add_node("request_clarification", request_clarification)
    graph.add_node("handle_tool_failure", handle_tool_failure)
    graph.add_node("reject_out_of_scope", reject_out_of_scope)
    graph.add_node("evaluate_result", evaluate_result)

    graph.add_edge(START, "classify_request")
    graph.add_conditional_edges(
        "classify_request",
        route_after_classification,
        {
            "reject_out_of_scope": "reject_out_of_scope",
            "extract_entities": "extract_entities",
        },
    )
    graph.add_edge("extract_entities", "retrieve_knowledge")
    graph.add_edge("retrieve_knowledge", "query_ontology")
    graph.add_edge("query_ontology", "plan_tools")
    graph.add_edge("plan_tools", "execute_tools")
    graph.add_edge("execute_tools", "decide_next_action")
    graph.add_conditional_edges(
        "decide_next_action",
        route_after_decision,
        {
            "request_clarification": "request_clarification",
            "handle_tool_failure": "handle_tool_failure",
            "generate_response": "generate_response",
        },
    )
    graph.add_edge("generate_response", "evaluate_result")
    graph.add_edge("request_clarification", "evaluate_result")
    graph.add_edge("handle_tool_failure", "evaluate_result")
    graph.add_edge("reject_out_of_scope", "evaluate_result")
    graph.add_edge("evaluate_result", END)

    return graph.compile()


async def run_workflow(
    request: SupportRequestCreate,
    *,
    request_id: str | None = None,
    mcp_client: OpsGraphMCPClient | None = None,
    retriever: KnowledgeRetriever | None = None,
    ontology_graph: Graph | None = None,
    llm_provider: LLMProvider | None = None,
) -> SupportRequestResponse:
    """Execute the full OpsGraph workflow and return a structured response."""
    req_id = request_id or f"REQ-{uuid4().hex[:8].upper()}"
    workflow = build_opsgraph_workflow(
        mcp_client=mcp_client,
        retriever=retriever,
        ontology_graph=ontology_graph,
        llm_provider=llm_provider,
    )

    initial_state: OpsGraphState = {
        "request_id": req_id,
        "message": request.message,
        "employee_id": request.employee_id,
        "channel": request.channel,
        "trace": [],
    }
    final_state: OpsGraphState = await workflow.ainvoke(initial_state)

    evidence = list(final_state.get("rag_evidence", [])) + list(
        final_state.get("ontology_facts", [])
    )
    return SupportRequestResponse(
        request_id=req_id,
        status=final_state.get("status", WorkflowStatus.COMPLETED),
        category=final_state.get("category", IssueCategory.UNKNOWN),
        priority=final_state.get("priority", PriorityLevel.MEDIUM),
        action=final_state.get("action", ActionType.PROVIDE_GUIDANCE),
        entities=final_state.get("entities", ExtractedEntities()),
        response_text=final_state.get("response_text", ""),
        evidence=evidence,
        tool_calls=final_state.get("tool_calls", []),
        trace=final_state.get("trace", []),
        provider_mode=final_state.get("provider_mode", "mock"),
    )