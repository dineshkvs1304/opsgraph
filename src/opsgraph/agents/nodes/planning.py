"""Tool planning and next-action decision nodes for OpsGraph."""

import time

from opsgraph.agents.state import OpsGraphState, PlannedToolCall
from opsgraph.api.schemas import (
    ActionType,
    ExecutionStepTrace,
    ExtractedEntities,
    IssueCategory,
    PriorityLevel,
)


def plan_tools(state: OpsGraphState) -> OpsGraphState:
    """Plan which MCP tools to invoke based on issue category and extracted entities."""
    start = time.perf_counter()
    category = state.get("category", IssueCategory.UNKNOWN)
    entities = state.get("entities", ExtractedEntities())

    planned: list[PlannedToolCall] = []
    if entities.employee_id:
        planned.append(
            {
                "tool_name": "get_employee_details",
                "arguments": {"employee_id": entities.employee_id},
            }
        )
        planned.append(
            {
                "tool_name": "get_ticket_details",
                "arguments": {"employee_id": entities.employee_id},
            }
        )

    if category == IssueCategory.VPN and (entities.device_id or entities.employee_id):
        args = (
            {"device_id": entities.device_id}
            if entities.device_id
            else {"employee_id": entities.employee_id}
        )
        planned.append({"tool_name": "get_device_vpn_status", "arguments": args})
    elif category == IssueCategory.DEVICE and (entities.device_id or entities.employee_id):
        args = (
            {"device_id": entities.device_id}
            if entities.device_id
            else {"employee_id": entities.employee_id}
        )
        planned.append({"tool_name": "get_device_details", "arguments": args})

    if category not in {IssueCategory.UNKNOWN, IssueCategory.OUT_OF_SCOPE}:
        planned.append(
            {
                "tool_name": "get_troubleshooting_steps",
                "arguments": {"category": category.value},
            }
        )

    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    trace = list(state.get("trace", []))
    trace.append(
        ExecutionStepTrace(
            node_name="plan_tools",
            status="ok",
            duration_ms=duration_ms,
            details={"planned_tools": [p["tool_name"] for p in planned]},
        )
    )
    return {"planned_tools": planned, "trace": trace}


def decide_next_action(state: OpsGraphState) -> OpsGraphState:
    """Determine the next workflow action based on entities, priority, and tool results."""
    start = time.perf_counter()
    category = state.get("category", IssueCategory.UNKNOWN)
    priority = state.get("priority", PriorityLevel.MEDIUM)
    entities = state.get("entities", ExtractedEntities())
    tool_calls = state.get("tool_calls", [])

    tool_failure = any(not call.success for call in tool_calls)

    if category == IssueCategory.OUT_OF_SCOPE:
        action = ActionType.REJECT_OUT_OF_SCOPE
    elif category == IssueCategory.UNKNOWN or (
        category in {IssueCategory.VPN, IssueCategory.DEVICE, IssueCategory.ACCESS}
        and not entities.employee_id
        and not entities.device_id
    ):
        action = ActionType.REQUEST_CLARIFICATION
    elif priority in {PriorityLevel.HIGH, PriorityLevel.CRITICAL}:
        action = ActionType.ESCALATE
    elif category == IssueCategory.DEVICE:
        action = ActionType.CREATE_TICKET
    else:
        action = ActionType.PROVIDE_GUIDANCE

    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    trace = list(state.get("trace", []))
    trace.append(
        ExecutionStepTrace(
            node_name="decide_next_action",
            status="ok",
            duration_ms=duration_ms,
            details={"action": action.value, "tool_failure_detected": tool_failure},
        )
    )
    return {
        "action": action,
        "tool_failure_detected": tool_failure,
        "trace": trace,
    }