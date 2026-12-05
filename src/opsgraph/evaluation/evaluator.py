"""Golden dataset evaluation runner and JSON/Markdown report generator."""

import json
import time
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session, sessionmaker

from opsgraph.agents import run_workflow
from opsgraph.api.schemas import SupportRequestCreate, ToolCallRecord, WorkflowStatus
from opsgraph.database import create_db_engine, create_session_factory, init_db
from opsgraph.database.seed import seed_database
from opsgraph.evaluation.golden_dataset import GoldenCase, get_default_golden_cases
from opsgraph.evaluation.metrics import (
    aggregate_case_metrics,
    compute_response_groundedness,
    compute_tool_selection_accuracy,
)
from opsgraph.knowledge import KnowledgeRetriever
from opsgraph.knowledge.ontology import build_enterprise_ontology
from opsgraph.tools import (
    OpsGraphMCPClient,
    device_tools,
    employee_tools,
    knowledge_tools,
    ticket_tools,
)


class InProcessToolClient(OpsGraphMCPClient):
    """Fast in-process tool executor backed by the exact same SQLite tool functions.

    Used by the 32-case evaluation harness so CI and regression runs finish in seconds
    while exercising the real LangGraph graph, ChromaDB RAG, RDFLib ontology, and SQLite.
    """

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        super().__init__()
        self._session_factory = session_factory

    async def call_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any] | None = None,
    ) -> ToolCallRecord:
        args = arguments or {}
        start = time.perf_counter()
        try:
            with self._session_factory() as session:
                result = self._dispatch(session, tool_name, args)
            return ToolCallRecord(
                tool_name=tool_name,
                arguments=args,
                success=True,
                result=result,
                duration_ms=round((time.perf_counter() - start) * 1000, 2),
                attempts=1,
            )
        except Exception as exc:
            return ToolCallRecord(
                tool_name=tool_name,
                arguments=args,
                success=False,
                error=str(exc),
                duration_ms=round((time.perf_counter() - start) * 1000, 2),
                attempts=1,
            )

    @staticmethod
    def _dispatch(session: Session, tool_name: str, args: dict[str, Any]) -> dict[str, Any]:
        if tool_name == "get_employee_details":
            return employee_tools.get_employee_details(session, **args)
        if tool_name == "get_employee_department":
            return employee_tools.get_employee_department(session, **args)
        if tool_name == "get_employee_manager":
            return employee_tools.get_employee_manager(session, **args)
        if tool_name == "get_device_details":
            return device_tools.get_device_details(session, **args)
        if tool_name == "check_device_status":
            return device_tools.check_device_status(session, **args)
        if tool_name == "get_device_vpn_status":
            return device_tools.get_device_vpn_status(session, **args)
        if tool_name == "create_support_ticket":
            return ticket_tools.create_support_ticket(session, **args)
        if tool_name == "get_ticket_details":
            return ticket_tools.get_ticket_details(session, **args)
        if tool_name == "update_ticket_status":
            return ticket_tools.update_ticket_status(session, **args)
        if tool_name == "search_internal_knowledge":
            return knowledge_tools.search_internal_knowledge(**args)
        if tool_name == "get_troubleshooting_steps":
            return knowledge_tools.get_troubleshooting_steps(**args)
        raise ValueError(f"Unknown tool: {tool_name}")


async def run_golden_evaluation(
    cases: list[GoldenCase] | None = None,
    *,
    documents_dir: Path = Path("data/documents"),
) -> dict[str, Any]:
    """Execute OpsGraph across all golden cases and return a structured report."""
    golden_cases = cases if cases is not None else get_default_golden_cases()

    engine = create_db_engine("sqlite:///:memory:")
    init_db(engine)
    session_factory = create_session_factory(engine)
    with session_factory() as session:
        seed_database(session)

    tool_client = InProcessToolClient(session_factory)
    retriever = KnowledgeRetriever(collection_name="eval_golden_knowledge")
    if documents_dir.exists():
        retriever.ingest_directory(documents_dir)
    ontology_graph = build_enterprise_ontology()

    case_results: list[dict[str, Any]] = []
    for case in golden_cases:
        req = SupportRequestCreate(employee_id=case.employee_id, message=case.message)
        resp = await run_workflow(
            req,
            request_id=case.case_id,
            mcp_client=tool_client,
            retriever=retriever,
            ontology_graph=ontology_graph,
        )

        actual_tools = [t.tool_name for t in resp.tool_calls]
        tool_exec_rate = (
            round(sum(1 for t in resp.tool_calls if t.success) / len(resp.tool_calls), 4)
            if resp.tool_calls
            else 1.0
        )

        case_results.append(
            {
                "case_id": case.case_id,
                "expected_category": case.expected_category,
                "actual_category": resp.category.value,
                "expected_priority": case.expected_priority,
                "actual_priority": resp.priority.value,
                "expected_action": case.expected_action,
                "actual_action": resp.action.value,
                "action_match": resp.action.value == case.expected_action,
                "completed_or_clarified": resp.status
                in {WorkflowStatus.COMPLETED, WorkflowStatus.NEEDS_CLARIFICATION},
                "tool_selection_accuracy": compute_tool_selection_accuracy(
                    case.expected_tools, actual_tools
                ),
                "tool_execution_success_rate": tool_exec_rate,
                "groundedness": compute_response_groundedness(
                    resp.response_text, case.expected_evidence_keywords
                ),
            }
        )

    engine.dispose()
    summary = aggregate_case_metrics(case_results)
    return {"summary": summary, "cases": case_results}


def write_evaluation_reports(
    report: dict[str, Any],
    *,
    json_path: Path,
    markdown_path: Path,
) -> None:
    """Write evaluation results to JSON and Markdown report files."""
    json_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)

    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    s = report["summary"]
    cls = s["classification"]
    md_lines = [
        "# OpsGraph Golden Evaluation Report",
        "",
        f"- **Total Golden Cases:** {s['total_cases']}",
        f"- **Classification Accuracy:** {cls['accuracy']:.2%}",
        f"- **Classification Macro F1:** {cls['macro_f1']:.2%}",
        f"- **Priority Accuracy:** {s['priority_accuracy']:.2%}",
        f"- **Workflow Routing Accuracy:** {s['workflow']['routing_accuracy']:.2%}",
        f"- **Workflow Completion Rate:** {s['workflow']['completion_rate']:.2%}",
        f"- **Tool Selection Accuracy:** {s['tools']['selection_accuracy']:.2%}",
        f"- **Tool Execution Success Rate:** {s['tools']['execution_success_rate']:.2%}",
        f"- **Response Groundedness:** {s['response']['groundedness']:.2%}",
        "",
    ]
    markdown_path.write_text("\n".join(md_lines), encoding="utf-8")