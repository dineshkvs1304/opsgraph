"""End-to-end integration tests for the compiled OpsGraph LangGraph workflow."""

from pathlib import Path

import pytest

from opsgraph.agents import run_workflow
from opsgraph.api.schemas import (
    ActionType,
    IssueCategory,
    PriorityLevel,
    SupportRequestCreate,
    WorkflowStatus,
)
from opsgraph.database import create_db_engine, create_session_factory, init_db
from opsgraph.database.seed import seed_database
from opsgraph.tools import OpsGraphMCPClient


@pytest.fixture()
def mcp_client(tmp_path: Path) -> OpsGraphMCPClient:
    db_file = tmp_path / "workflow_test.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    engine = create_db_engine(db_url)
    init_db(engine)
    session_factory = create_session_factory(engine)
    with session_factory() as session:
        seed_database(session)
    engine.dispose()
    return OpsGraphMCPClient(database_url=db_url)


async def test_core_vpn_workflow_end_to_end(mcp_client: OpsGraphMCPClient) -> None:
    request = SupportRequestCreate(
        employee_id="EMP-1001",
        message=(
            "My laptop VPN is not connecting. "
            "I have an important client meeting in 30 minutes. Can you help?"
        ),
    )
    response = await run_workflow(request, request_id="REQ-VPN-1", mcp_client=mcp_client)

    assert response.status == WorkflowStatus.COMPLETED
    assert response.category == IssueCategory.VPN
    assert response.priority == PriorityLevel.HIGH
    assert response.action == ActionType.ESCALATE
    assert "expired" in response.response_text.lower()
    assert len(response.tool_calls) >= 3
    assert all(call.success for call in response.tool_calls)
    trace_nodes = [step.node_name for step in response.trace]
    assert trace_nodes == [
        "classify_request",
        "extract_entities",
        "retrieve_knowledge",
        "query_ontology",
        "plan_tools",
        "execute_tools",
        "decide_next_action",
        "generate_response",
        "evaluate_result",
    ]


async def test_out_of_scope_workflow_short_circuits(mcp_client: OpsGraphMCPClient) -> None:
    request = SupportRequestCreate(message="What is on the cafeteria lunch menu today?")
    response = await run_workflow(request, request_id="REQ-OOS-1", mcp_client=mcp_client)

    assert response.status == WorkflowStatus.COMPLETED
    assert response.category == IssueCategory.OUT_OF_SCOPE
    assert response.action == ActionType.REJECT_OUT_OF_SCOPE
    assert response.tool_calls == []
    assert [s.node_name for s in response.trace] == [
        "classify_request",
        "reject_out_of_scope",
        "evaluate_result",
    ]


async def test_missing_employee_id_requests_clarification(
    mcp_client: OpsGraphMCPClient,
) -> None:
    request = SupportRequestCreate(message="My VPN is not connecting.")
    response = await run_workflow(request, request_id="REQ-CLR-1", mcp_client=mcp_client)

    assert response.status == WorkflowStatus.NEEDS_CLARIFICATION
    assert response.action == ActionType.REQUEST_CLARIFICATION
    assert "employee id" in response.response_text.lower()