"""Failure-path and edge-case tests across OpsGraph core modules."""

import json
import logging
from pathlib import Path
from typing import Any

import pytest

from opsgraph.agents import run_workflow
from opsgraph.api.schemas import (
    EvidenceItem,
    SupportRequestCreate,
    ToolCallRecord,
    WorkflowStatus,
)
from opsgraph.knowledge import (
    DocumentRecord,
    chunk_fixed_size,
    create_embedding_provider,
    load_documents,
)
from opsgraph.observability import JsonLogFormatter, configure_logging
from opsgraph.providers import LLMResponse, ProviderError
from opsgraph.tools import OpsGraphMCPClient


class _FailingMCPClient(OpsGraphMCPClient):
    async def call_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any] | None = None,
    ) -> ToolCallRecord:
        return ToolCallRecord(
            tool_name=tool_name,
            arguments=arguments or {},
            success=False,
            error="Simulated MCP server unavailable",
            duration_ms=5.0,
            attempts=2,
        )


class _FailingLLMProvider:
    @property
    def provider_mode(self) -> str:
        return "real"

    def generate_grounded_response(
        self,
        *,
        message: str,
        category: str,
        priority: str,
        action: str,
        evidence: list[EvidenceItem],
        tool_calls: list[ToolCallRecord],
        context: dict[str, Any] | None = None,
    ) -> LLMResponse:
        raise ProviderError("Simulated upstream LLM 503 error")


def test_missing_documents_dir_raises_file_not_found() -> None:
    with pytest.raises(FileNotFoundError):
        load_documents(Path("data/does_not_exist_dir"))


def test_invalid_chunk_and_embedding_parameters() -> None:
    doc = DocumentRecord(
        doc_id="d1", title="T", category="vpn", source_path="d1.md", content="hello world"
    )
    with pytest.raises(ValueError):
        chunk_fixed_size(doc, chunk_size=0)
    with pytest.raises(ValueError):
        chunk_fixed_size(doc, chunk_size=100, overlap=100)
    with pytest.raises(ValueError):
        create_embedding_provider("nonexistent_embedder")


async def test_workflow_recovers_gracefully_on_mcp_failure() -> None:
    req = SupportRequestCreate(
        employee_id="EMP-1001",
        message="My laptop VPN is not connecting before my client meeting in 30 minutes.",
    )
    resp = await run_workflow(req, mcp_client=_FailingMCPClient())
    assert resp.status == WorkflowStatus.FAILED
    assert "unavailable" in resp.response_text.lower()
    assert any(step.node_name == "handle_tool_failure" for step in resp.trace)


async def test_workflow_handles_llm_provider_failure() -> None:
    class _OkClient(OpsGraphMCPClient):
        async def call_tool(
            self,
            tool_name: str,
            arguments: dict[str, Any] | None = None,
        ) -> ToolCallRecord:
            return ToolCallRecord(
                tool_name=tool_name,
                arguments=arguments or {},
                success=True,
                result={"found": True},
                duration_ms=1.0,
                attempts=1,
            )

    req = SupportRequestCreate(
        employee_id="EMP-1001",
        message="How do I reset my corporate SSO password?",
    )
    resp = await run_workflow(
        req, mcp_client=_OkClient(), llm_provider=_FailingLLMProvider()
    )
    assert resp.status == WorkflowStatus.FAILED
    assert "failed" in resp.response_text.lower()


def test_structured_json_logging() -> None:
    logger = configure_logging("DEBUG")
    assert logger.level == logging.DEBUG
    formatter = JsonLogFormatter()
    record = logging.LogRecord(
        name="opsgraph.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="workflow completed",
        args=(),
        exc_info=None,
    )
    parsed = json.loads(formatter.format(record))
    assert parsed["level"] == "INFO"
    assert parsed["message"] == "workflow completed"