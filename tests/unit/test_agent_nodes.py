"""Unit tests for OpsGraph intake, planning, and routing functions."""

from opsgraph.agents.nodes.intake import classify_request, extract_entities
from opsgraph.agents.nodes.planning import decide_next_action, plan_tools
from opsgraph.agents.routing import route_after_classification, route_after_decision
from opsgraph.agents.state import OpsGraphState
from opsgraph.api.schemas import ActionType, IssueCategory, PriorityLevel, ToolCallRecord


def test_classify_and_extract_core_vpn_scenario() -> None:
    state: OpsGraphState = {
        "request_id": "REQ-1",
        "employee_id": "EMP-1001",
        "message": (
            "My laptop VPN is not connecting. "
            "I have an important client meeting in 30 minutes. Can you help?"
        ),
    }
    classified = classify_request(state)
    assert classified["category"] == IssueCategory.VPN
    assert classified["priority"] == PriorityLevel.HIGH

    merged: OpsGraphState = {**state, **classified}
    extracted = extract_entities(merged)
    assert extracted["entities"].employee_id == "EMP-1001"
    assert extracted["entities"].software_name == "VPN"
    assert extracted["entities"].urgency_cue is not None

    planned = plan_tools({**merged, **extracted})
    tool_names = [t["tool_name"] for t in planned["planned_tools"]]
    assert "get_employee_details" in tool_names
    assert "get_device_vpn_status" in tool_names
    assert "get_ticket_details" in tool_names


def test_out_of_scope_routing() -> None:
    state: OpsGraphState = {"message": "What is on the cafeteria lunch menu today?"}
    classified = classify_request(state)
    assert classified["category"] == IssueCategory.OUT_OF_SCOPE
    assert route_after_classification(classified) == "reject_out_of_scope"


def test_missing_employee_id_triggers_clarification() -> None:
    state: OpsGraphState = {"message": "My VPN is not connecting."}
    classified = classify_request(state)
    extracted = extract_entities({**state, **classified})
    decided = decide_next_action({**state, **classified, **extracted})

    assert decided["action"] == ActionType.REQUEST_CLARIFICATION
    assert route_after_decision(decided) == "request_clarification"


def test_tool_failure_routes_to_failure_handler() -> None:
    state: OpsGraphState = {
        "category": IssueCategory.VPN,
        "priority": PriorityLevel.HIGH,
        "message": "VPN broken for EMP-1001",
        "employee_id": "EMP-1001",
        "tool_calls": [
            ToolCallRecord(
                tool_name="get_device_vpn_status",
                arguments={"employee_id": "EMP-1001"},
                success=False,
                error="MCP timeout",
                duration_ms=100.0,
                attempts=2,
            )
        ],
    }
    extracted = extract_entities(state)
    decided = decide_next_action({**state, **extracted})
    assert decided["tool_failure_detected"] is True
    assert route_after_decision(decided) == "handle_tool_failure"