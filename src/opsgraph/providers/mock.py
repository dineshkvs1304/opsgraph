"""Deterministic mock LLM provider for offline, zero-cost OpsGraph execution."""

import time
from typing import Any

from opsgraph.api.schemas import EvidenceItem, ToolCallRecord
from opsgraph.providers.base import LLMResponse


class MockLLMProvider:
    """Deterministic provider that synthesizes evidence-grounded IT responses."""

    def __init__(self, model_name: str = "opsgraph-deterministic-mock-v1") -> None:
        self._model_name = model_name

    @property
    def provider_mode(self) -> str:
        return "mock"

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
        start = time.perf_counter()
        lines: list[str] = [
            f"[Mock Mode] Issue classified as '{category}' "
            f"(priority: {priority}, action: {action})."
        ]

        for call in tool_calls:
            if not call.success or not call.result:
                continue
            if call.tool_name == "get_employee_details" and call.result.get("found"):
                lines.append(
                    f"Employee: {call.result['full_name']} ({call.result['department']})."
                )
            elif call.tool_name == "get_device_vpn_status" and call.result.get("found"):
                lines.append(
                    f"Device {call.result['device_id']} VPN check: {call.result['diagnosis']}"
                )
            elif call.tool_name == "get_device_details" and call.result.get("found"):
                lines.append(
                    f"Device {call.result['device_id']} ({call.result['hostname']}) "
                    f"status: {call.result['status']}."
                )
            elif call.tool_name == "get_troubleshooting_steps" and call.result.get("found"):
                steps = call.result.get("steps", [])
                if steps:
                    lines.append("Recommended steps:")
                    for idx, step in enumerate(steps, start=1):
                        lines.append(f"{idx}. {step}")

        rag_items = [e for e in evidence if e.source_type == "rag"]
        if rag_items:
            titles = ", ".join(dict.fromkeys(item.title for item in rag_items[:3]))
            lines.append(f"Policy evidence (RAG): {titles}.")

        ont_items = [e for e in evidence if e.source_type == "ontology"]
        if ont_items:
            lines.append(f"Enterprise graph (Ontology): {ont_items[0].content}")

        content = "\n".join(lines)
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        return LLMResponse(
            content=content,
            provider_mode="mock",
            model_name=self._model_name,
            prompt_tokens=len(message.split()),
            completion_tokens=len(content.split()),
            latency_ms=latency_ms,
        )