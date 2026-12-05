"""Conditional routing functions for the OpsGraph LangGraph workflow."""

from typing import Literal

from opsgraph.agents.state import OpsGraphState
from opsgraph.api.schemas import ActionType, IssueCategory


def route_after_classification(
    state: OpsGraphState,
) -> Literal["reject_out_of_scope", "extract_entities"]:
    """Short-circuit out-of-scope requests before running enterprise tools."""
    if state.get("category") == IssueCategory.OUT_OF_SCOPE:
        return "reject_out_of_scope"
    return "extract_entities"


def route_after_decision(
    state: OpsGraphState,
) -> Literal["request_clarification", "handle_tool_failure", "generate_response"]:
    """Route based on the decide_next_action outcome."""
    action = state.get("action")
    if action == ActionType.REQUEST_CLARIFICATION:
        return "request_clarification"
    if state.get("tool_failure_detected", False):
        return "handle_tool_failure"
    return "generate_response"