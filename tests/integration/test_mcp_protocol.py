"""Integration tests for real MCP client-server communication over stdio."""

from pathlib import Path

import pytest

from opsgraph.database import create_db_engine, create_session_factory, init_db
from opsgraph.database.seed import seed_database
from opsgraph.tools import OpsGraphMCPClient


@pytest.fixture()
def seeded_db_url(tmp_path: Path) -> str:
    db_file = tmp_path / "test_mcp.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    engine = create_db_engine(db_url)
    init_db(engine)
    session_factory = create_session_factory(engine)
    with session_factory() as session:
        seed_database(session)
    engine.dispose()
    return db_url


async def test_mcp_list_tools_exposes_all_eleven_tools(seeded_db_url: str) -> None:
    client = OpsGraphMCPClient(database_url=seeded_db_url)
    tools = await client.list_tools()
    tool_names = {tool["name"] for tool in tools}

    expected = {
        "get_employee_details",
        "get_employee_department",
        "get_employee_manager",
        "get_device_details",
        "check_device_status",
        "get_device_vpn_status",
        "create_support_ticket",
        "get_ticket_details",
        "update_ticket_status",
        "search_internal_knowledge",
        "get_troubleshooting_steps",
    }
    assert expected.issubset(tool_names)


async def test_mcp_vpn_incident_tool_chain(seeded_db_url: str) -> None:
    client = OpsGraphMCPClient(database_url=seeded_db_url)

    emp_record = await client.call_tool("get_employee_details", {"employee_id": "EMP-1001"})
    assert emp_record.success is True
    assert emp_record.result is not None
    assert emp_record.result["full_name"] == "Arjun Rao"

    vpn_record = await client.call_tool("get_device_vpn_status", {"employee_id": "EMP-1001"})
    assert vpn_record.success is True
    assert vpn_record.result is not None
    assert vpn_record.result["vpn_status"] == "disconnected"
    assert vpn_record.result["vpn_cert_valid"] is False

    ticket_record = await client.call_tool(
        "create_support_ticket",
        {
            "employee_id": "EMP-1001",
            "device_id": "DEV-2001",
            "category": "vpn",
            "priority": "high",
            "summary": "VPN certificate expired before client meeting",
            "description": "Automated ticket created during MCP integration test.",
        },
    )
    assert ticket_record.success is True
    assert ticket_record.result is not None
    assert ticket_record.result["created"] is True
    assert ticket_record.result["ticket_id"].startswith("TKT-")


async def test_mcp_unknown_employee_returns_not_found(seeded_db_url: str) -> None:
    client = OpsGraphMCPClient(database_url=seeded_db_url)
    record = await client.call_tool("get_employee_details", {"employee_id": "EMP-9999"})
    assert record.success is True
    assert record.result is not None
    assert record.result["found"] is False