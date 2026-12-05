"""Unit tests for OpsGraph SQLite models and repositories."""

from collections.abc import Iterator

import pytest
from sqlalchemy.orm import Session

from opsgraph.database import (
    DeviceModel,
    DeviceRepository,
    EmployeeModel,
    EmployeeRepository,
    TicketModel,
    TicketRepository,
    WorkflowRunModel,
    WorkflowRunRepository,
    create_db_engine,
    create_session_factory,
    init_db,
)


@pytest.fixture()
def db_session() -> Iterator[Session]:
    engine = create_db_engine("sqlite:///:memory:")
    init_db(engine)
    session_factory = create_session_factory(engine)
    with session_factory() as session:
        yield session
    engine.dispose()


def test_employee_and_manager_lookup(db_session: Session) -> None:
    manager = EmployeeModel(
        employee_id="EMP-1000",
        full_name="Priya Nair",
        email="priya.nair@corp.example",
        department="Engineering",
        role="Engineering Manager",
    )
    employee = EmployeeModel(
        employee_id="EMP-1001",
        full_name="Arjun Rao",
        email="arjun.rao@corp.example",
        department="Engineering",
        role="Software Engineer",
        manager_id="EMP-1000",
    )
    db_session.add_all([manager, employee])
    db_session.commit()

    repo = EmployeeRepository(db_session)
    fetched = repo.get_by_id("EMP-1001")
    fetched_manager = repo.get_manager("EMP-1001")

    assert fetched is not None
    assert fetched.department == "Engineering"
    assert fetched_manager is not None
    assert fetched_manager.employee_id == "EMP-1000"


def test_device_and_ticket_repositories(db_session: Session) -> None:
    employee = EmployeeModel(
        employee_id="EMP-1001",
        full_name="Arjun Rao",
        email="arjun.rao@corp.example",
        department="Engineering",
        role="Software Engineer",
    )
    device = DeviceModel(
        device_id="DEV-2001",
        employee_id="EMP-1001",
        hostname="CORP-LAP-2001",
        os_version="Windows 11 Enterprise",
        vpn_status="disconnected",
        vpn_cert_valid=False,
    )
    db_session.add_all([employee, device])
    db_session.commit()

    device_repo = DeviceRepository(db_session)
    devices = device_repo.list_by_employee("EMP-1001")
    assert len(devices) == 1
    assert devices[0].vpn_cert_valid is False

    ticket_repo = TicketRepository(db_session)
    created = ticket_repo.create(
        TicketModel(
            ticket_id="TKT-5001",
            employee_id="EMP-1001",
            device_id="DEV-2001",
            category="vpn",
            priority="high",
            summary="VPN client fails to connect",
            description="Client meeting in 30 minutes.",
        )
    )
    assert created.status == "open"

    updated = ticket_repo.update_status("TKT-5001", "in_progress")
    assert updated is not None
    assert updated.status == "in_progress"


def test_workflow_run_repository(db_session: Session) -> None:
    repo = WorkflowRunRepository(db_session)
    run = WorkflowRunModel(
        request_id="REQ-100",
        employee_id="EMP-1001",
        message="My laptop VPN is not connecting.",
        status="completed",
        category="vpn",
        priority="high",
    )
    repo.save(run)

    fetched = repo.get_by_id("REQ-100")
    assert fetched is not None
    assert fetched.category == "vpn"
    assert len(repo.list_recent()) == 1