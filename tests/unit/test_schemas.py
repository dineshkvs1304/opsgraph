"""Unit tests for OpsGraph Pydantic domain schemas."""

import pytest
from pydantic import ValidationError

from opsgraph.api.schemas import (
    ActionType,
    EvidenceItem,
    ExtractedEntities,
    IssueCategory,
    PriorityLevel,
    SupportRequestCreate,
    SupportRequestResponse,
    ToolCallRecord,
    WorkflowStatus,
)


def test_support_request_create_valid() -> None:
    req = SupportRequestCreate(
        employee_id="EMP-1001",
        message="My laptop VPN is not connecting. I have a client meeting in 30 minutes.",
    )
    assert req.employee_id == "EMP-1001"
    assert req.channel == "web"


def test_support_request_create_rejects_short_message() -> None:
    with pytest.raises(ValidationError):
        SupportRequestCreate(message="Hi")


def test_evidence_item_validates_score_bounds() -> None:
    valid = EvidenceItem(
        source_type="rag",
        source_id="vpn_policy#chunk_0",
        title="VPN Policy",
        content="Restart the VPN client.",
        score=0.92,
    )
    assert valid.score == 0.92

    with pytest.raises(ValidationError):
        EvidenceItem(
            source_type="rag",
            source_id="vpn_policy#chunk_1",
            title="VPN Policy",
            content="Invalid score",
            score=1.5,
        )


def test_support_request_response_serialization() -> None:
    response = SupportRequestResponse(
        request_id="REQ-001",
        status=WorkflowStatus.COMPLETED,
        category=IssueCategory.VPN,
        priority=PriorityLevel.HIGH,
        action=ActionType.PROVIDE_GUIDANCE,
        entities=ExtractedEntities(employee_id="EMP-1001", urgency_cue="30 minutes"),
        response_text="Please restart your VPN client and verify your certificate.",
        tool_calls=[
            ToolCallRecord(
                tool_name="get_device_vpn_status",
                arguments={"device_id": "DEV-2001"},
                success=True,
                result={"vpn_connected": False},
                duration_ms=12.4,
            )
        ],
    )
    dumped = response.model_dump()
    assert dumped["category"] == "vpn"
    assert dumped["priority"] == "high"
    assert dumped["provider_mode"] == "mock"
    assert len(dumped["tool_calls"]) == 1