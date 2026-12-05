"""FastAPI v1 route handlers for OpsGraph."""

import json
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Query, Request, status

from opsgraph.agents import run_workflow
from opsgraph.api.schemas import (
    SupportRequestCreate,
    SupportRequestResponse,
    WorkflowStatus,
)
from opsgraph.database import WorkflowRunModel, WorkflowRunRepository
from opsgraph.evaluation import run_golden_evaluation
from opsgraph.evaluation.evaluator import InProcessToolClient
from opsgraph.knowledge import KnowledgeRetriever
from opsgraph.knowledge.ontology import build_enterprise_ontology

router = APIRouter(prefix="/api/v1", tags=["opsgraph"])

_TOOL_CATALOG: list[dict[str, str]] = [
    {"name": "get_employee_details", "domain": "employee"},
    {"name": "get_employee_department", "domain": "employee"},
    {"name": "get_employee_manager", "domain": "employee"},
    {"name": "get_device_details", "domain": "device"},
    {"name": "check_device_status", "domain": "device"},
    {"name": "get_device_vpn_status", "domain": "device"},
    {"name": "create_support_ticket", "domain": "ticket"},
    {"name": "get_ticket_details", "domain": "ticket"},
    {"name": "update_ticket_status", "domain": "ticket"},
    {"name": "search_internal_knowledge", "domain": "knowledge"},
    {"name": "get_troubleshooting_steps", "domain": "knowledge"},
]


@router.get("/health")
def api_health(request: Request) -> dict[str, Any]:
    """Return API v1 health and active provider mode."""
    return {
        "status": "ok",
        "service": "opsgraph",
        "version": "0.1.0",
        "provider_mode": request.app.state.settings.llm_provider,
    }


@router.post("/requests", status_code=status.HTTP_201_CREATED)
def create_request(payload: SupportRequestCreate, request: Request) -> dict[str, Any]:
    """Persist a new IT support request in PENDING state."""
    request_id = f"REQ-{uuid4().hex[:8].upper()}"
    session_factory = request.app.state.session_factory
    with session_factory() as session:
        repo = WorkflowRunRepository(session)
        run = WorkflowRunModel(
            request_id=request_id,
            employee_id=payload.employee_id,
            message=payload.message,
            status=WorkflowStatus.PENDING.value,
        )
        repo.save(run)
    return {
        "request_id": request_id,
        "status": WorkflowStatus.PENDING.value,
        "employee_id": payload.employee_id,
        "message": payload.message,
    }


@router.post("/requests/{request_id}/execute", response_model=SupportRequestResponse)
async def execute_request(request_id: str, request: Request) -> SupportRequestResponse:
    """Execute the LangGraph workflow for a previously created request."""
    session_factory = request.app.state.session_factory
    with session_factory() as session:
        repo = WorkflowRunRepository(session)
        run = repo.get_by_id(request_id)
        if run is None:
            raise HTTPException(status_code=404, detail=f"Request '{request_id}' not found.")
        req_payload = SupportRequestCreate(
            employee_id=run.employee_id,
            message=run.message,
        )

    tool_client = InProcessToolClient(session_factory)
    retriever: KnowledgeRetriever = request.app.state.retriever
    ontology_graph = request.app.state.ontology_graph

    response = await run_workflow(
        req_payload,
        request_id=request_id,
        mcp_client=tool_client,
        retriever=retriever,
        ontology_graph=ontology_graph,
    )

    eval_summary = {
        "completed": response.status == WorkflowStatus.COMPLETED,
        "tool_count": len(response.tool_calls),
        "evidence_count": len(response.evidence),
        "trace_steps": len(response.trace),
    }

    with session_factory() as session:
        repo = WorkflowRunRepository(session)
        updated = WorkflowRunModel(
            request_id=request_id,
            employee_id=req_payload.employee_id,
            message=req_payload.message,
            status=response.status.value,
            category=response.category.value,
            priority=response.priority.value,
            action=response.action.value,
            response_text=response.response_text,
            provider_mode=response.provider_mode,
            trace_json=json.dumps([t.model_dump(mode="json") for t in response.trace]),
            evidence_json=json.dumps([e.model_dump(mode="json") for e in response.evidence]),
            tool_calls_json=json.dumps([c.model_dump(mode="json") for c in response.tool_calls]),
            evaluation_json=json.dumps(eval_summary),
        )
        repo.save(updated)

    return response


@router.get("/requests/{request_id}")
def get_request(request_id: str, request: Request) -> dict[str, Any]:
    """Retrieve a stored request and its latest execution result."""
    with request.app.state.session_factory() as session:
        run = WorkflowRunRepository(session).get_by_id(request_id)
        if run is None:
            raise HTTPException(status_code=404, detail=f"Request '{request_id}' not found.")
        return {
            "request_id": run.request_id,
            "employee_id": run.employee_id,
            "message": run.message,
            "status": run.status,
            "category": run.category,
            "priority": run.priority,
            "action": run.action,
            "response_text": run.response_text,
            "provider_mode": run.provider_mode,
        }


@router.get("/requests/{request_id}/trace")
def get_request_trace(request_id: str, request: Request) -> dict[str, Any]:
    """Retrieve the LangGraph execution trace for a request."""
    with request.app.state.session_factory() as session:
        run = WorkflowRunRepository(session).get_by_id(request_id)
        if run is None:
            raise HTTPException(status_code=404, detail=f"Request '{request_id}' not found.")
        return {
            "request_id": run.request_id,
            "trace": json.loads(run.trace_json),
            "tool_calls": json.loads(run.tool_calls_json),
        }


@router.get("/requests/{request_id}/evaluation")
def get_request_evaluation(request_id: str, request: Request) -> dict[str, Any]:
    """Retrieve runtime evaluation metrics for a specific request."""
    with request.app.state.session_factory() as session:
        run = WorkflowRunRepository(session).get_by_id(request_id)
        if run is None:
            raise HTTPException(status_code=404, detail=f"Request '{request_id}' not found.")
        return {
            "request_id": run.request_id,
            "evaluation": json.loads(run.evaluation_json),
        }


@router.get("/tools")
def list_tools() -> dict[str, Any]:
    """List all registered OpsGraph MCP enterprise tools."""
    return {"count": len(_TOOL_CATALOG), "tools": _TOOL_CATALOG}


@router.get("/knowledge/search")
def search_knowledge(
    request: Request,
    q: str = Query(..., min_length=2, description="Semantic search query"),
    top_k: int = Query(default=3, ge=1, le=10),
    category: str | None = Query(default=None),
) -> dict[str, Any]:
    """Search indexed enterprise IT policies in ChromaDB."""
    retriever: KnowledgeRetriever = request.app.state.retriever
    items = retriever.retrieve(q, top_k=top_k, category=category)
    return {
        "query": q,
        "count": len(items),
        "results": [item.model_dump() for item in items],
    }


@router.post("/knowledge/ingest")
def ingest_knowledge(request: Request) -> dict[str, Any]:
    """Incrementally ingest enterprise documents from the configured directory."""
    retriever: KnowledgeRetriever = request.app.state.retriever
    docs_dir: Path = request.app.state.documents_dir
    stats = retriever.ingest_directory(docs_dir)
    return {"documents_dir": docs_dir.as_posix(), **stats}


@router.get("/evaluations/latest")
async def get_latest_evaluation(request: Request) -> dict[str, Any]:
    """Return the latest golden evaluation summary (runs once on demand if empty)."""
    if request.app.state.latest_evaluation is None:
        report = await run_golden_evaluation(documents_dir=request.app.state.documents_dir)
        request.app.state.latest_evaluation = report["summary"]
    return {"summary": request.app.state.latest_evaluation}


def init_app_knowledge_state(app: Any, documents_dir: Path) -> None:
    """Attach ChromaDB retriever and RDFLib ontology graph to FastAPI app.state."""
    retriever = KnowledgeRetriever(collection_name="opsgraph_api_knowledge")
    if documents_dir.exists():
        retriever.ingest_directory(documents_dir)
    app.state.retriever = retriever
    app.state.ontology_graph = build_enterprise_ontology()
    app.state.documents_dir = documents_dir
    app.state.latest_evaluation = None