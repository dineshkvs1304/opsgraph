"""IT support ticket management tool implementations."""

from typing import Any
from uuid import uuid4

from sqlalchemy.orm import Session

from opsgraph.database import EmployeeRepository, TicketModel, TicketRepository


def create_support_ticket(
    session: Session,
    employee_id: str,
    category: str,
    priority: str,
    summary: str,
    description: str,
    device_id: str | None = None,
) -> dict[str, Any]:
    """Create a new IT support ticket in the enterprise database."""
    emp_repo = EmployeeRepository(session)
    if emp_repo.get_by_id(employee_id) is None:
        return {"created": False, "error": f"Employee '{employee_id}' not found."}

    ticket_id = f"TKT-{uuid4().hex[:6].upper()}"
    ticket = TicketModel(
        ticket_id=ticket_id,
        employee_id=employee_id,
        device_id=device_id,
        category=category,
        priority=priority,
        status="open",
        summary=summary,
        description=description,
    )
    repo = TicketRepository(session)
    created = repo.create(ticket)
    return {
        "created": True,
        "ticket_id": created.ticket_id,
        "employee_id": created.employee_id,
        "device_id": created.device_id,
        "category": created.category,
        "priority": created.priority,
        "status": created.status,
        "summary": created.summary,
    }


def get_ticket_details(
    session: Session,
    ticket_id: str | None = None,
    employee_id: str | None = None,
) -> dict[str, Any]:
    """Retrieve a specific ticket by ticket_id or list tickets for an employee."""
    repo = TicketRepository(session)
    if ticket_id:
        ticket = repo.get_by_id(ticket_id)
        if ticket is None:
            return {"found": False, "error": f"Ticket '{ticket_id}' not found."}
        return {
            "found": True,
            "ticket": {
                "ticket_id": ticket.ticket_id,
                "employee_id": ticket.employee_id,
                "device_id": ticket.device_id,
                "category": ticket.category,
                "priority": ticket.priority,
                "status": ticket.status,
                "summary": ticket.summary,
                "description": ticket.description,
            },
        }

    if employee_id:
        tickets = repo.list_by_employee(employee_id)
        return {
            "found": len(tickets) > 0,
            "employee_id": employee_id,
            "tickets": [
                {
                    "ticket_id": t.ticket_id,
                    "category": t.category,
                    "priority": t.priority,
                    "status": t.status,
                    "summary": t.summary,
                }
                for t in tickets
            ],
        }

    return {"found": False, "error": "Provide either ticket_id or employee_id."}


def update_ticket_status(
    session: Session,
    ticket_id: str,
    new_status: str,
) -> dict[str, Any]:
    """Update the status of an existing IT support ticket."""
    allowed = {"open", "in_progress", "waiting_user", "resolved", "closed"}
    if new_status not in allowed:
        return {"updated": False, "error": f"Invalid status '{new_status}'."}

    repo = TicketRepository(session)
    updated = repo.update_status(ticket_id, new_status)
    if updated is None:
        return {"updated": False, "error": f"Ticket '{ticket_id}' not found."}

    return {
        "updated": True,
        "ticket_id": updated.ticket_id,
        "status": updated.status,
    }