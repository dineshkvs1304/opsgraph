"""Idempotent enterprise sample data seeding for OpsGraph."""

from sqlalchemy.orm import Session

from opsgraph.database.models import DeviceModel, EmployeeModel, TicketModel


def get_seed_employees() -> list[EmployeeModel]:
    """Return deterministic enterprise employee records."""
    return [
        EmployeeModel(
            employee_id="EMP-1000",
            full_name="Priya Nair",
            email="priya.nair@corp.example",
            department="Engineering",
            role="Engineering Manager",
            manager_id=None,
            location="Bengaluru",
            is_active=True,
        ),
        EmployeeModel(
            employee_id="EMP-1001",
            full_name="Arjun Rao",
            email="arjun.rao@corp.example",
            department="Engineering",
            role="Senior Software Engineer",
            manager_id="EMP-1000",
            location="Bengaluru",
            is_active=True,
        ),
        EmployeeModel(
            employee_id="EMP-1002",
            full_name="Meera Krishnan",
            email="meera.krishnan@corp.example",
            department="Finance",
            role="Financial Analyst",
            manager_id="EMP-1005",
            location="Hyderabad",
            is_active=True,
        ),
        EmployeeModel(
            employee_id="EMP-1003",
            full_name="Rohan Verma",
            email="rohan.verma@corp.example",
            department="IT Operations",
            role="Systems Administrator",
            manager_id="EMP-1000",
            location="Bengaluru",
            is_active=True,
        ),
        EmployeeModel(
            employee_id="EMP-1004",
            full_name="Ananya Das",
            email="ananya.das@corp.example",
            department="Security",
            role="Security Analyst",
            manager_id="EMP-1005",
            location="Chennai",
            is_active=True,
        ),
        EmployeeModel(
            employee_id="EMP-1005",
            full_name="Vikram Iyer",
            email="vikram.iyer@corp.example",
            department="Finance",
            role="Finance Director",
            manager_id=None,
            location="Hyderabad",
            is_active=True,
        ),
    ]


def get_seed_devices() -> list[DeviceModel]:
    """Return deterministic corporate device records."""
    return [
        DeviceModel(
            device_id="DEV-2001",
            employee_id="EMP-1001",
            hostname="CORP-LAP-2001",
            os_version="Windows 11 Enterprise 23H2",
            status="healthy",
            vpn_status="disconnected",
            vpn_cert_valid=False,
        ),
        DeviceModel(
            device_id="DEV-2002",
            employee_id="EMP-1002",
            hostname="CORP-LAP-2002",
            os_version="Windows 11 Enterprise 23H2",
            status="degraded",
            vpn_status="connected",
            vpn_cert_valid=True,
        ),
        DeviceModel(
            device_id="DEV-2003",
            employee_id="EMP-1003",
            hostname="CORP-LAP-2003",
            os_version="Ubuntu 24.04 LTS",
            status="healthy",
            vpn_status="connected",
            vpn_cert_valid=True,
        ),
        DeviceModel(
            device_id="DEV-2004",
            employee_id="EMP-1004",
            hostname="CORP-MAC-2004",
            os_version="macOS 15.1",
            status="healthy",
            vpn_status="disconnected",
            vpn_cert_valid=True,
        ),
    ]


def get_seed_tickets() -> list[TicketModel]:
    """Return deterministic existing IT support ticket records."""
    return [
        TicketModel(
            ticket_id="TKT-5001",
            employee_id="EMP-1001",
            device_id="DEV-2001",
            category="vpn",
            priority="high",
            status="open",
            summary="Intermittent VPN authentication errors",
            description="VPN client reported certificate validation warning earlier this week.",
        ),
        TicketModel(
            ticket_id="TKT-5002",
            employee_id="EMP-1002",
            device_id="DEV-2002",
            category="device",
            priority="medium",
            status="in_progress",
            summary="Laptop battery draining rapidly",
            description="Battery drops from 100% to 20% in under 90 minutes.",
        ),
        TicketModel(
            ticket_id="TKT-5003",
            employee_id="EMP-1004",
            device_id="DEV-2004",
            category="access",
            priority="low",
            status="resolved",
            summary="Request read-only access to SIEM dashboard",
            description="Approved by Finance Director and provisioned.",
        ),
    ]


def seed_database(session: Session) -> dict[str, int]:
    """Idempotently seed employees, devices, and tickets into the database."""
    employees = get_seed_employees()
    devices = get_seed_devices()
    tickets = get_seed_tickets()

    for emp in employees:
        session.merge(emp)
    session.flush()

    for dev in devices:
        session.merge(dev)
    session.flush()

    for tkt in tickets:
        session.merge(tkt)

    session.commit()
    return {
        "employees": len(employees),
        "devices": len(devices),
        "tickets": len(tickets),
    }