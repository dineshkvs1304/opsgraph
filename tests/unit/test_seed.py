"""Unit tests for idempotent enterprise database seeding."""

from opsgraph.database import (
    DeviceRepository,
    EmployeeRepository,
    TicketRepository,
    create_db_engine,
    create_session_factory,
    init_db,
)
from opsgraph.database.seed import seed_database


def test_seed_database_is_idempotent() -> None:
    engine = create_db_engine("sqlite:///:memory:")
    init_db(engine)
    session_factory = create_session_factory(engine)

    with session_factory() as session:
        first_counts = seed_database(session)
        second_counts = seed_database(session)

        assert first_counts == {"employees": 6, "devices": 4, "tickets": 3}
        assert second_counts == first_counts

        emp_repo = EmployeeRepository(session)
        dev_repo = DeviceRepository(session)
        tkt_repo = TicketRepository(session)

        assert len(emp_repo.list_all()) == 6
        arjun_devices = dev_repo.list_by_employee("EMP-1001")
        assert len(arjun_devices) == 1
        assert arjun_devices[0].vpn_cert_valid is False
        assert len(tkt_repo.list_by_employee("EMP-1001")) == 1

    engine.dispose()