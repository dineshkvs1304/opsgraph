"""Repository classes for accessing OpsGraph enterprise SQLite data."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from opsgraph.database.models import (
    DeviceModel,
    EmployeeModel,
    TicketModel,
    WorkflowRunModel,
)


class EmployeeRepository:
    """Data access layer for enterprise employees."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, employee_id: str) -> EmployeeModel | None:
        return self._session.get(EmployeeModel, employee_id)

    def get_manager(self, employee_id: str) -> EmployeeModel | None:
        employee = self.get_by_id(employee_id)
        if employee is None or employee.manager_id is None:
            return None
        return self.get_by_id(employee.manager_id)

    def list_all(self) -> list[EmployeeModel]:
        return list(self._session.scalars(select(EmployeeModel)).all())


class DeviceRepository:
    """Data access layer for corporate devices."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, device_id: str) -> DeviceModel | None:
        return self._session.get(DeviceModel, device_id)

    def list_by_employee(self, employee_id: str) -> list[DeviceModel]:
        stmt = select(DeviceModel).where(DeviceModel.employee_id == employee_id)
        return list(self._session.scalars(stmt).all())


class TicketRepository:
    """Data access layer for IT support tickets."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, ticket_id: str) -> TicketModel | None:
        return self._session.get(TicketModel, ticket_id)

    def list_by_employee(self, employee_id: str) -> list[TicketModel]:
        stmt = select(TicketModel).where(TicketModel.employee_id == employee_id)
        return list(self._session.scalars(stmt).all())

    def create(self, ticket: TicketModel) -> TicketModel:
        self._session.add(ticket)
        self._session.commit()
        self._session.refresh(ticket)
        return ticket

    def update_status(self, ticket_id: str, new_status: str) -> TicketModel | None:
        ticket = self.get_by_id(ticket_id)
        if ticket is None:
            return None
        ticket.status = new_status
        self._session.commit()
        self._session.refresh(ticket)
        return ticket


class WorkflowRunRepository:
    """Data access layer for persisted OpsGraph workflow runs."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, request_id: str) -> WorkflowRunModel | None:
        return self._session.get(WorkflowRunModel, request_id)

    def save(self, run: WorkflowRunModel) -> WorkflowRunModel:
        merged = self._session.merge(run)
        self._session.commit()
        self._session.refresh(merged)
        return merged

    def list_recent(self, limit: int = 20) -> list[WorkflowRunModel]:
        stmt = select(WorkflowRunModel).order_by(WorkflowRunModel.created_at.desc()).limit(limit)
        return list(self._session.scalars(stmt).all())