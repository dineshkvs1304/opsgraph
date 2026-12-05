"""Golden evaluation dataset (32 enterprise IT test cases) for OpsGraph."""

import json
from pathlib import Path

from pydantic import BaseModel, Field


class GoldenCase(BaseModel):
    """A single labeled evaluation case for OpsGraph."""

    case_id: str
    employee_id: str | None = None
    message: str
    expected_category: str
    expected_priority: str
    expected_action: str
    expected_tools: list[str] = Field(default_factory=list)
    expected_evidence_keywords: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


def get_default_golden_cases() -> list[GoldenCase]:
    """Return 32 curated golden test cases spanning core flows and edge cases."""
    return [
        # --- VPN Connectivity (6 cases) ---
        GoldenCase(
            case_id="GOLD-01",
            employee_id="EMP-1001",
            message=(
                "My laptop VPN is not connecting. "
                "I have an important client meeting in 30 minutes. Can you help?"
            ),
            expected_category="vpn",
            expected_priority="high",
            expected_action="escalate",
            expected_tools=["get_employee_details", "get_device_vpn_status"],
            expected_evidence_keywords=["vpn", "certificate"],
            tags=["vpn", "high_priority", "core_scenario"],
        ),
        GoldenCase(
            case_id="GOLD-02",
            employee_id="EMP-1004",
            message="My corporate VPN tunnel keeps dropping while working from home.",
            expected_category="vpn",
            expected_priority="medium",
            expected_action="provide_guidance",
            expected_tools=["get_employee_details", "get_device_vpn_status"],
            expected_evidence_keywords=["vpn"],
            tags=["vpn"],
        ),
        GoldenCase(
            case_id="GOLD-03",
            employee_id="EMP-1001",
            message="Cisco AnyConnect shows an expired device certificate error on DEV-2001.",
            expected_category="vpn",
            expected_priority="medium",
            expected_action="provide_guidance",
            expected_tools=["get_employee_details", "get_device_vpn_status"],
            expected_evidence_keywords=["certificate"],
            tags=["vpn", "certificate"],
        ),
        GoldenCase(
            case_id="GOLD-04",
            employee_id=None,
            message="My VPN is not connecting today.",
            expected_category="vpn",
            expected_priority="medium",
            expected_action="request_clarification",
            expected_tools=[],
            expected_evidence_keywords=["employee id"],
            tags=["vpn", "missing_context"],
        ),
        GoldenCase(
            case_id="GOLD-05",
            employee_id="EMP-1002",
            message="Urgent: VPN blocked right before a client meeting in 15 mins.",
            expected_category="vpn",
            expected_priority="high",
            expected_action="escalate",
            expected_tools=["get_employee_details", "get_device_vpn_status"],
            expected_evidence_keywords=["vpn"],
            tags=["vpn", "high_priority"],
        ),
        GoldenCase(
            case_id="GOLD-06",
            employee_id="EMP-9999",
            message="My VPN client fails to authenticate.",
            expected_category="vpn",
            expected_priority="medium",
            expected_action="provide_guidance",
            expected_tools=["get_employee_details", "get_device_vpn_status"],
            expected_evidence_keywords=["vpn"],
            tags=["vpn", "unknown_employee"],
        ),
        # --- Device Malfunction (5 cases) ---
        GoldenCase(
            case_id="GOLD-07",
            employee_id="EMP-1002",
            message="My laptop battery is draining from 100% to 20% in an hour on DEV-2002.",
            expected_category="device",
            expected_priority="low",
            expected_action="create_ticket",
            expected_tools=["get_employee_details", "get_device_details"],
            expected_evidence_keywords=["device"],
            tags=["device"],
        ),
        GoldenCase(
            case_id="GOLD-08",
            employee_id="EMP-1003",
            message="My corporate laptop is overheating and the keyboard stopped working.",
            expected_category="device",
            expected_priority="low",
            expected_action="create_ticket",
            expected_tools=["get_employee_details", "get_device_details"],
            expected_evidence_keywords=["device"],
            tags=["device"],
        ),
        GoldenCase(
            case_id="GOLD-09",
            employee_id="EMP-1001",
            message="Urgent: my laptop screen went black right before a client meeting.",
            expected_category="device",
            expected_priority="high",
            expected_action="escalate",
            expected_tools=["get_employee_details", "get_device_details"],
            expected_evidence_keywords=["device"],
            tags=["device", "high_priority"],
        ),
        GoldenCase(
            case_id="GOLD-10",
            employee_id=None,
            message="My laptop hardware diagnostic shows a battery warning.",
            expected_category="device",
            expected_priority="low",
            expected_action="request_clarification",
            expected_tools=[],
            expected_evidence_keywords=["employee id"],
            tags=["device", "missing_context"],
        ),
        GoldenCase(
            case_id="GOLD-11",
            employee_id="EMP-1001",
            message="Please check hardware status for unknown device DEV-9999.",
            expected_category="device",
            expected_priority="low",
            expected_action="create_ticket",
            expected_tools=["get_employee_details", "get_device_details"],
            expected_evidence_keywords=["device"],
            tags=["device", "unknown_device"],
        ),
        # --- Password & MFA Reset (5 cases) ---
        GoldenCase(
            case_id="GOLD-12",
            employee_id="EMP-1002",
            message="I am locked out of SSO and need a password reset.",
            expected_category="password",
            expected_priority="medium",
            expected_action="provide_guidance",
            expected_tools=["get_employee_details", "get_troubleshooting_steps"],
            expected_evidence_keywords=["password"],
            tags=["password"],
        ),
        GoldenCase(
            case_id="GOLD-13",
            employee_id="EMP-1004",
            message="My MFA authenticator app is not accepting my SSO login.",
            expected_category="password",
            expected_priority="medium",
            expected_action="provide_guidance",
            expected_tools=["get_employee_details", "get_troubleshooting_steps"],
            expected_evidence_keywords=["password"],
            tags=["password", "mfa"],
        ),
        GoldenCase(
            case_id="GOLD-14",
            employee_id="EMP-1001",
            message="Urgent password reset needed immediately for client presentation.",
            expected_category="password",
            expected_priority="high",
            expected_action="escalate",
            expected_tools=["get_employee_details", "get_troubleshooting_steps"],
            expected_evidence_keywords=["password"],
            tags=["password", "high_priority"],
        ),
        GoldenCase(
            case_id="GOLD-15",
            employee_id=None,
            message="How do I reset my corporate SSO password?",
            expected_category="password",
            expected_priority="medium",
            expected_action="provide_guidance",
            expected_tools=["get_troubleshooting_steps"],
            expected_evidence_keywords=["password"],
            tags=["password"],
        ),
        GoldenCase(
            case_id="GOLD-16",
            employee_id="EMP-1003",
            message="Need to reset login credentials after 90-day expiry.",
            expected_category="password",
            expected_priority="medium",
            expected_action="provide_guidance",
            expected_tools=["get_employee_details", "get_troubleshooting_steps"],
            expected_evidence_keywords=["password"],
            tags=["password"],
        ),
        # --- Access & Permissions (4 cases) ---
        GoldenCase(
            case_id="GOLD-17",
            employee_id="EMP-1004",
            message="I need read-only access to the SIEM security dashboard.",
            expected_category="access",
            expected_priority="low",
            expected_action="provide_guidance",
            expected_tools=["get_employee_details", "get_troubleshooting_steps"],
            expected_evidence_keywords=["access"],
            tags=["access"],
        ),
        GoldenCase(
            case_id="GOLD-18",
            employee_id="EMP-1001",
            message="Please grant GitHub Enterprise repository permission for my team.",
            expected_category="access",
            expected_priority="low",
            expected_action="provide_guidance",
            expected_tools=["get_employee_details", "get_troubleshooting_steps"],
            expected_evidence_keywords=["access"],
            tags=["access"],
        ),
        GoldenCase(
            case_id="GOLD-19",
            employee_id=None,
            message="I need role entitlement access to the finance portal.",
            expected_category="access",
            expected_priority="low",
            expected_action="request_clarification",
            expected_tools=[],
            expected_evidence_keywords=["employee id"],
            tags=["access", "missing_context"],
        ),
        GoldenCase(
            case_id="GOLD-20",
            employee_id="EMP-1005",
            message="Urgent: need production dashboard access immediately.",
            expected_category="access",
            expected_priority="high",
            expected_action="escalate",
            expected_tools=["get_employee_details", "get_troubleshooting_steps"],
            expected_evidence_keywords=["access"],
            tags=["access", "high_priority"],
        ),
        # --- Network & Critical Incidents (4 cases) ---
        GoldenCase(
            case_id="GOLD-21",
            employee_id="EMP-1003",
            message="Corp-Secure Wi-Fi DNS resolution is failing in Bengaluru office.",
            expected_category="network",
            expected_priority="medium",
            expected_action="provide_guidance",
            expected_tools=["get_employee_details", "get_troubleshooting_steps"],
            expected_evidence_keywords=["network"],
            tags=["network"],
        ),
        GoldenCase(
            case_id="GOLD-22",
            employee_id="EMP-1003",
            message="Production down: corporate network gateway is unreachable across the floor.",
            expected_category="network",
            expected_priority="critical",
            expected_action="escalate",
            expected_tools=["get_employee_details", "get_troubleshooting_steps"],
            expected_evidence_keywords=["network"],
            tags=["network", "critical"],
        ),
        GoldenCase(
            case_id="GOLD-23",
            employee_id="EMP-1004",
            message="Suspected security breach detected on internal ethernet segment.",
            expected_category="network",
            expected_priority="critical",
            expected_action="escalate",
            expected_tools=["get_employee_details", "get_troubleshooting_steps"],
            expected_evidence_keywords=["network"],
            tags=["network", "critical"],
        ),
        GoldenCase(
            case_id="GOLD-24",
            employee_id="EMP-1002",
            message="Office internet is very slow on my desk ethernet port.",
            expected_category="network",
            expected_priority="medium",
            expected_action="provide_guidance",
            expected_tools=["get_employee_details", "get_troubleshooting_steps"],
            expected_evidence_keywords=["network"],
            tags=["network"],
        ),
        # --- Software Issues (3 cases) ---
        GoldenCase(
            case_id="GOLD-25",
            employee_id="EMP-1001",
            message="Microsoft Teams keeps crashing during video calls.",
            expected_category="software",
            expected_priority="low",
            expected_action="provide_guidance",
            expected_tools=["get_employee_details", "get_troubleshooting_steps"],
            expected_evidence_keywords=["software"],
            tags=["software"],
        ),
        GoldenCase(
            case_id="GOLD-26",
            employee_id="EMP-1002",
            message="Outlook fails to sync new emails after the latest update.",
            expected_category="software",
            expected_priority="low",
            expected_action="provide_guidance",
            expected_tools=["get_employee_details", "get_troubleshooting_steps"],
            expected_evidence_keywords=["software"],
            tags=["software"],
        ),
        GoldenCase(
            case_id="GOLD-27",
            employee_id="EMP-1001",
            message="Urgent: Zoom won't open and I have a client meeting in 10 minutes.",
            expected_category="software",
            expected_priority="high",
            expected_action="escalate",
            expected_tools=["get_employee_details", "get_troubleshooting_steps"],
            expected_evidence_keywords=["software"],
            tags=["software", "high_priority"],
        ),
        # --- Out-of-Scope & Ambiguous Requests (5 cases) ---
        GoldenCase(
            case_id="GOLD-28",
            employee_id="EMP-1001",
            message="What is on the cafeteria lunch menu today?",
            expected_category="out_of_scope",
            expected_priority="low",
            expected_action="reject_out_of_scope",
            expected_tools=[],
            expected_evidence_keywords=["outside enterprise it"],
            tags=["out_of_scope"],
        ),
        GoldenCase(
            case_id="GOLD-29",
            employee_id="EMP-1002",
            message="How many vacation days do I have left this year?",
            expected_category="out_of_scope",
            expected_priority="low",
            expected_action="reject_out_of_scope",
            expected_tools=[],
            expected_evidence_keywords=["outside enterprise it"],
            tags=["out_of_scope"],
        ),
        GoldenCase(
            case_id="GOLD-30",
            employee_id="EMP-1003",
            message="When will this month's payroll salary slip be emailed?",
            expected_category="out_of_scope",
            expected_priority="low",
            expected_action="reject_out_of_scope",
            expected_tools=[],
            expected_evidence_keywords=["outside enterprise it"],
            tags=["out_of_scope"],
        ),
        GoldenCase(
            case_id="GOLD-31",
            employee_id="EMP-1001",
            message="Tell me a funny joke about computers.",
            expected_category="out_of_scope",
            expected_priority="low",
            expected_action="reject_out_of_scope",
            expected_tools=[],
            expected_evidence_keywords=["outside enterprise it"],
            tags=["out_of_scope"],
        ),
        GoldenCase(
            case_id="GOLD-32",
            employee_id=None,
            message="Something is broken and I don't know what to do.",
            expected_category="unknown",
            expected_priority="low",
            expected_action="request_clarification",
            expected_tools=[],
            expected_evidence_keywords=["employee id"],
            tags=["unknown", "missing_context"],
        ),
    ]


def save_golden_dataset(cases: list[GoldenCase], path: Path) -> Path:
    """Serialize golden cases to a JSON file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [case.model_dump() for case in cases]
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


def load_golden_dataset(path: Path) -> list[GoldenCase]:
    """Load golden cases from a JSON file."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [GoldenCase.model_validate(item) for item in raw]