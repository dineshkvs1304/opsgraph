"""Official Python MCP Server exposing OpsGraph enterprise tools over stdio."""

from typing import Any

from mcp.server.fastmcp import FastMCP

from opsgraph.database import create_db_engine, create_session_factory, init_db
from opsgraph.tools import device_tools, employee_tools, knowledge_tools, ticket_tools

mcp = FastMCP("opsgraph-enterprise-tools")

_engine = create_db_engine()
init_db(_engine)
_session_factory = create_session_factory(_engine)


@mcp.tool()
def get_employee_details(employee_id: str) -> dict[str, Any]:
    """Retrieve full profile details for an enterprise employee."""
    with _session_factory() as session:
        return employee_tools.get_employee_details(session, employee_id=employee_id)


@mcp.tool()
def get_employee_department(employee_id: str) -> dict[str, Any]:
    """Retrieve department and office location for an employee."""
    with _session_factory() as session:
        return employee_tools.get_employee_department(session, employee_id=employee_id)


@mcp.tool()
def get_employee_manager(employee_id: str) -> dict[str, Any]:
    """Retrieve direct manager details for an employee."""
    with _session_factory() as session:
        return employee_tools.get_employee_manager(session, employee_id=employee_id)


@mcp.tool()
def get_device_details(
    device_id: str | None = None,
    employee_id: str | None = None,
) -> dict[str, Any]:
    """Retrieve corporate device details by device_id or employee_id."""
    with _session_factory() as session:
        return device_tools.get_device_details(
            session, device_id=device_id, employee_id=employee_id
        )


@mcp.tool()
def check_device_status(device_id: str) -> dict[str, Any]:
    """Check health status of a corporate device."""
    with _session_factory() as session:
        return device_tools.check_device_status(session, device_id=device_id)


@mcp.tool()
def get_device_vpn_status(
    device_id: str | None = None,
    employee_id: str | None = None,
) -> dict[str, Any]:
    """Inspect VPN connectivity and certificate validity for a corporate device."""
    with _session_factory() as session:
        return device_tools.get_device_vpn_status(
            session, device_id=device_id, employee_id=employee_id
        )


@mcp.tool()
def create_support_ticket(
    employee_id: str,
    category: str,
    priority: str,
    summary: str,
    description: str,
    device_id: str | None = None,
) -> dict[str, Any]:
    """Create a new IT support ticket."""
    with _session_factory() as session:
        return ticket_tools.create_support_ticket(
            session,
            employee_id=employee_id,
            category=category,
            priority=priority,
            summary=summary,
            description=description,
            device_id=device_id,
        )


@mcp.tool()
def get_ticket_details(
    ticket_id: str | None = None,
    employee_id: str | None = None,
) -> dict[str, Any]:
    """Retrieve a ticket by ticket_id or list existing tickets for an employee."""
    with _session_factory() as session:
        return ticket_tools.get_ticket_details(
            session, ticket_id=ticket_id, employee_id=employee_id
        )


@mcp.tool()
def update_ticket_status(ticket_id: str, new_status: str) -> dict[str, Any]:
    """Update the status of an existing IT support ticket."""
    with _session_factory() as session:
        return ticket_tools.update_ticket_status(
            session, ticket_id=ticket_id, new_status=new_status
        )


@mcp.tool()
def search_internal_knowledge(query: str, top_k: int = 3) -> dict[str, Any]:
    """Search internal IT runbooks and policies."""
    return knowledge_tools.search_internal_knowledge(query=query, top_k=top_k)


@mcp.tool()
def get_troubleshooting_steps(category: str) -> dict[str, Any]:
    """Retrieve structured troubleshooting steps for an IT issue category."""
    return knowledge_tools.get_troubleshooting_steps(category=category)


def main() -> None:
    """Run the OpsGraph MCP server over stdio transport."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()