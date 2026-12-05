"""Strongly typed shared state for the OpsGraph LangGraph workflow."""

from typing import Any, TypedDict

from opsgraph.api.schemas import (
    ActionType,
    EvidenceItem,
    ExecutionStepTrace,
    ExtractedEntities,
    IssueCategory,
    PriorityLevel,
    ToolCallRecord,
    WorkflowStatus,
)


class PlannedToolCall(TypedDict):
    """A single tool invocation planned by the plan_tools node."""

    tool_name: str
    arguments: dict[str, Any]


class OpsGraphState(TypedDict, total=False):
    """Shared state passed between LangGraph nodes."""

    # Input
    request_id: str
    message: str
    employee_id: str | None
    channel: str

    # Intake & Classification
    category: IssueCategory
    priority: PriorityLevel
    entities: ExtractedEntities

    # Knowledge & Ontology
    rag_evidence: list[EvidenceItem]
    ontology_facts: list[EvidenceItem]

    # Tool Planning & Execution
    planned_tools: list[PlannedToolCall]
    tool_calls: list[ToolCallRecord]
    tool_failure_detected: bool
    retry_count: int

    # Decision & Output
    action: ActionType
    status: WorkflowStatus
    response_text: str
    provider_mode: str

    # Observability & Evaluation
    trace: list[ExecutionStepTrace]
    evaluation: dict[str, Any]
    errors: list[str]