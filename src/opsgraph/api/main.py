"""FastAPI application entrypoint and app factory for OpsGraph."""

from pathlib import Path

from fastapi import FastAPI

from opsgraph.api.routes.ops import init_app_knowledge_state
from opsgraph.api.routes.ops import router as v1_router
from opsgraph.config import get_settings
from opsgraph.database import create_db_engine, create_session_factory, init_db
from opsgraph.database.seed import seed_database


def create_app(
    *,
    database_url: str | None = None,
    documents_dir: Path = Path("data/documents"),
) -> FastAPI:
    """Create and configure the OpsGraph FastAPI application."""
    settings = get_settings()
    app = FastAPI(
        title="OpsGraph API",
        description="Enterprise Agentic Workflow & Intelligence Platform",
        version="0.1.0",
    )

    engine = create_db_engine(database_url or settings.database_url)
    init_db(engine)
    session_factory = create_session_factory(engine)
    with session_factory() as session:
        seed_database(session)

    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = session_factory
    init_app_knowledge_state(app, documents_dir=documents_dir)

    @app.get("/health", tags=["health"])
    def root_health() -> dict[str, str]:
        return {"status": "ok", "service": "opsgraph"}

    app.include_router(v1_router)
    return app


app = create_app()