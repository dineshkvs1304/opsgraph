"""Base interfaces and typed response models for OpsGraph LLM providers."""

from typing import Any, Protocol

from pydantic import BaseModel, Field

from opsgraph.api.schemas import EvidenceItem, ToolCallRecord


class ProviderError(RuntimeError):
    """Raised when an LLM provider fails to generate a valid response."""


class LLMResponse(BaseModel):
    """Structured output returned by any OpsGraph LLM provider."""

    content: str = Field(..., min_length=1)
    provider_mode: str = Field(..., description="'mock' or 'real'")
    model_name: str
    prompt_tokens: int = Field(default=0, ge=0)
    completion_tokens: int = Field(default=0, ge=0)
    latency_ms: float = Field(default=0.0, ge=0.0)


class LLMProvider(Protocol):
    """Protocol implemented by both mock and real LLM providers."""

    @property
    def provider_mode(self) -> str: ...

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
    ) -> LLMResponse: ...