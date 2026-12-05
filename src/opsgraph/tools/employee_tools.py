"""Enterprise employee lookup tool implementations."""

from typing import Any

from sqlalchemy.orm import Session

from opsgraph.database import EmployeeRepository


def get_employee_details(session: Session, employee_id: str) -> dict[str, Any]:
    """Return full profile details for an employee."""
    repo = EmployeeRepository(session)
    emp = repo.get_by_id(employee_id)
    if emp is None:
        return {"found": False, "error": f"Employee '{employee_id}' not found."}
    return {
        "found": True,
        "employee_id": emp.employee_id,
        "full_name": emp.full_name,
        "email": emp.email,
        "department": emp.department,
        "role": emp.role,
        "manager_id": emp.manager_id,
        "location": emp.location,
        "is_active": emp.is_active,
    }


def get_employee_department(session: Session, employee_id: str) -> dict[str, Any]:
    """Return the department and location for an employee."""
    repo = EmployeeRepository(session)
    emp = repo.get_by_id(employee_id)
    if emp is None:
        return {"found": False, "error": f"Employee '{employee_id}' not found."}
    return {
        "found": True,
        "employee_id": emp.employee_id,
        "department": emp.department,
        "location": emp.location,
    }


def get_employee_manager(session: Session, employee_id: str) -> dict[str, Any]:
    """Return the direct manager for an employee."""
    repo = EmployeeRepository(session)
    emp = repo.get_by_id(employee_id)
    if emp is None:
        return {"found": False, "error": f"Employee '{employee_id}' not found."}
    manager = repo.get_manager(employee_id)
    if manager is None:
        return {
            "found": True,
            "employee_id": employee_id,
            "manager": None,
            "message": "Employee has no assigned manager.",
        }
    return {
        "found": True,
        "employee_id": employee_id,
        "manager": {
            "employee_id": manager.employee_id,
            "full_name": manager.full_name,
            "email": manager.email,
            "department": manager.department,
            "role": manager.role,
        },
    }