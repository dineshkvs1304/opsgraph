"""Core Pydantic domain models and enums for OpsGraph."""

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class IssueCategory(StrEnum):
    """Supported enterprise IT support categories."""

    VPN = "vpn"
    DEVICE = "device"
    PASSWORD = "password"
    ACCESS = "access"
    NETWORK = "network"
    SOFTWARE = "software"
    OUT_OF_SCOPE = "out_of_scope"
    UNKNOWN = "unknown"


class PriorityLevel(StrEnum):
    """Incident priority levels."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TicketStatus(StrEnum):
    """Lifecycle states for IT support tickets."""

    OPEN = "open"
    IN_PROGRESS = "in_progress"
    WAITING_USER = "waiting_user"
    RESOLVED = "resolved"
    CLOSED = "closed"


class WorkflowStatus(StrEnum):
    """Execution states for an OpsGraph workflow run."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    NEEDS_CLARIFICATION = "needs_clarification"
    FAILED = "failed"


class ActionType(StrEnum):
    """Final action selected by the decision node."""

    PROVIDE_GUIDANCE = "provide_guidance"
    CREATE_TICKET = "create_ticket"
    ESCALATE = "escalate"
    REQUEST_CLARIFICATION = "request_clarification"
    REJECT_OUT_OF_SCOPE = "reject_out_of_scope"


class SupportRequestCreate(BaseModel):
    """Incoming IT support request submitted by an employee."""

    employee_id: str | None = Field(
        default=None,
        description="Optional enterprise employee identifier (e.g., EMP-1001).",
    )
    message: str = Field(
        ...,
        min_length=5,
        max_length=2000,
        description="Natural-language description of the IT issue.",
    )
    channel: str = Field(default="web", min_length=1, max_length=50)


class ExtractedEntities(BaseModel):
    """Structured entities extracted from the user request."""

    employee_id: str | None = None
    device_id: str | None = None
    software_name: str | None = None
    urgency_cue: str | None = None
    ticket_id: str | None = None


class EvidenceItem(BaseModel):
    """A single piece of retrieved RAG or ontology evidence."""

    source_type: str = Field(..., description="e.g., 'rag', 'ontology', or 'mcp'")
    source_id: str = Field(..., description="Chunk ID, URI, or tool call ID.")
    title: str
    content: str
    score: float | None = Field(default=None, ge=0.0, le=1.0)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ToolCallRecord(BaseModel):
    """Audit record for a single MCP tool invocation."""

    tool_name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    success: bool
    result: dict[str, Any] | None = None
    error: str | None = None
    duration_ms: float = Field(..., ge=0.0)
    attempts: int = Field(default=1, ge=1)


class ExecutionStepTrace(BaseModel):
    """Trace entry for a single LangGraph node execution."""

    node_name: str
    status: str = "ok"
    duration_ms: float = Field(..., ge=0.0)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    details: dict[str, Any] = Field(default_factory=dict)


class SupportRequestResponse(BaseModel):
    """Structured response returned after executing an OpsGraph workflow."""

    request_id: str
    status: WorkflowStatus
    category: IssueCategory
    priority: PriorityLevel
    action: ActionType
    entities: ExtractedEntities = Field(default_factory=ExtractedEntities)
    response_text: str
    evidence: list[EvidenceItem] = Field(default_factory=list)
    tool_calls: list[ToolCallRecord] = Field(default_factory=list)
    trace: list[ExecutionStepTrace] = Field(default_factory=list)
    provider_mode: str = Field(
        default="mock",
        description="Explicitly indicates whether 'mock' or a real LLM provider was used.",
    )
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))