"""Provider factory and configurable real OpenAI-compatible HTTP provider."""

import time
from typing import Any

import httpx

from opsgraph.api.schemas import EvidenceItem, ToolCallRecord
from opsgraph.config import Settings, get_settings
from opsgraph.providers.base import LLMProvider, LLMResponse, ProviderError
from opsgraph.providers.mock import MockLLMProvider


class OpenAICompatibleProvider:
    """Real LLM provider using an OpenAI-compatible Chat Completions endpoint."""

    def __init__(
        self,
        *,
        api_key: str,
        model_name: str = "gpt-4o-mini",
        timeout_seconds: int = 30,
        base_url: str = "https://api.openai.com/v1/chat/completions",
    ) -> None:
        if not api_key.strip():
            raise ProviderError("OPSGRAPH_LLM_API_KEY must be set when using a real LLM provider.")
        self._api_key = api_key
        self._model_name = model_name
        self._timeout = timeout_seconds
        self._base_url = base_url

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
        start = time.perf_counter()
        evidence_summary = "\n".join(
            f"- [{e.source_type}] {e.title}: {e.content[:200]}" for e in evidence[:5]
        )
        tool_summary = "\n".join(
            f"- {t.tool_name} (ok={t.success}): {t.result or t.error}" for t in tool_calls
        )
        prompt = (
            f"User request: {message}\n"
            f"Category: {category} | Priority: {priority} | Action: {action}\n"
            f"Tool results:\n{tool_summary}\n"
            f"Evidence:\n{evidence_summary}\n"
            "Provide a concise, evidence-grounded IT support response."
        )

        try:
            with httpx.Client(timeout=self._timeout) as client:
                resp = client.post(
                    self._base_url,
                    headers={"Authorization": f"Bearer {self._api_key}"},
                    json={
                        "model": self._model_name,
                        "messages": [
                            {
                                "role": "system",
                                "content": (
                                    "You are OpsGraph, an enterprise IT operations assistant. "
                                    "Ground every claim strictly in the provided evidence."
                                ),
                            },
                            {"role": "user", "content": prompt},
                        ],
                        "temperature": 0.1,
                    },
                )
                resp.raise_for_status()
                payload = resp.json()
        except Exception as exc:
            raise ProviderError(f"Real LLM provider request failed: {exc}") from exc

        choices = payload.get("choices", [])
        if not choices or not choices[0].get("message", {}).get("content"):
            raise ProviderError("Real LLM provider returned an empty or malformed response.")

        usage = payload.get("usage", {})
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        return LLMResponse(
            content=str(choices[0]["message"]["content"]).strip(),
            provider_mode="real",
            model_name=self._model_name,
            prompt_tokens=int(usage.get("prompt_tokens", 0)),
            completion_tokens=int(usage.get("completion_tokens", 0)),
            latency_ms=latency_ms,
        )


def create_llm_provider(settings: Settings | None = None) -> LLMProvider:
    """Instantiate the configured LLM provider (defaults to deterministic mock)."""
    cfg = settings or get_settings()
    if cfg.is_mock_mode:
        return MockLLMProvider()
    return OpenAICompatibleProvider(
        api_key=cfg.llm_api_key,
        model_name=cfg.llm_model,
        timeout_seconds=cfg.llm_timeout_seconds,
    )