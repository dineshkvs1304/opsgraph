"""CLI script to initialize and seed the local OpsGraph SQLite database."""

from opsgraph.database import create_db_engine, create_session_factory, init_db
from opsgraph.database.seed import seed_database


def main() -> None:
    engine = create_db_engine()
    init_db(engine)
    session_factory = create_session_factory(engine)
    with session_factory() as session:
        counts = seed_database(session)
    print(f"Seeded OpsGraph database successfully: {counts}")


if __name__ == "__main__":
    main()