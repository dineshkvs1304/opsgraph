"""Unit tests for OpsGraph LLM provider abstraction."""

import pytest

from opsgraph.api.schemas import EvidenceItem, ToolCallRecord
from opsgraph.config import Settings
from opsgraph.providers import (
    MockLLMProvider,
    OpenAICompatibleProvider,
    ProviderError,
    create_llm_provider,
)


def test_mock_provider_generates_evidence_grounded_response() -> None:
    provider = MockLLMProvider()
    resp = provider.generate_grounded_response(
        message="My laptop VPN is not connecting before my client meeting.",
        category="vpn",
        priority="high",
        action="escalate",
        evidence=[
            EvidenceItem(
                source_type="rag",
                source_id="vpn#0",
                title="Enterprise VPN Troubleshooting Policy",
                content="Renew expired VPN certificate.",
                score=0.91,
            ),
            EvidenceItem(
                source_type="ontology",
                source_id="ops:POL-VPN",
                title="Enterprise VPN Troubleshooting Policy",
                content=(
                    "Ontology rule: issue 'vpn' requires "
                    "Enterprise VPN Troubleshooting Policy."
                ),
                score=1.0,
            ),
        ],
        tool_calls=[
            ToolCallRecord(
                tool_name="get_device_vpn_status",
                arguments={"employee_id": "EMP-1001"},
                success=True,
                result={
                    "found": True,
                    "device_id": "DEV-2001",
                    "diagnosis": "VPN certificate is expired or invalid; renewal required.",
                },
                duration_ms=10.5,
            )
        ],
    )
    assert resp.provider_mode == "mock"
    assert "DEV-2001" in resp.content
    assert "Enterprise VPN Troubleshooting Policy" in resp.content
    assert "Ontology rule" in resp.content


def test_factory_defaults_to_mock_and_rejects_missing_real_api_key() -> None:
    mock_settings = Settings(_env_file=None, llm_provider="mock")  # type: ignore[call-arg]
    provider = create_llm_provider(mock_settings)
    assert provider.provider_mode == "mock"

    real_no_key = Settings(
        _env_file=None, llm_provider="openai", llm_api_key=""  # type: ignore[call-arg]
    )
    with pytest.raises(ProviderError):
        create_llm_provider(real_no_key)

    real_with_key = Settings(
        _env_file=None, llm_provider="openai", llm_api_key="sk-test"  # type: ignore[call-arg]
    )
    real_provider = create_llm_provider(real_with_key)
    assert isinstance(real_provider, OpenAICompatibleProvider)
    assert real_provider.provider_mode == "real"