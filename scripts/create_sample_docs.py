"""Generate the 8 enterprise IT knowledge documents in data/documents/."""

from pathlib import Path

DOCUMENTS: dict[str, str] = {
    "vpn_troubleshooting_policy.md": """# Enterprise VPN Troubleshooting Policy
Category: vpn

## Overview
All remote employees must connect through the corporate VPN client using a valid device certificate.

## Common Causes of VPN Failure
1. Expired or revoked device VPN certificate.
2. Unstable home Wi-Fi or captive portal blocking UDP port 443.
3. Outdated VPN client version.

## Resolution Steps
1. Verify general internet connectivity outside the VPN.
2. Open the Corporate Certificate Portal and check certificate validity.
3. If expired, click Renew Device Certificate and restart the VPN client.
4. If the employee has an urgent client meeting within 60 minutes, escalate to IT Operations P1.
""",
    "laptop_troubleshooting_manual.md": """# Corporate Laptop Troubleshooting Manual
Category: device

## Hardware Health Checks
Run the corporate diagnostic utility to inspect battery health, disk SMART status, and thermal logs.

## Battery Drain Issues
If battery drops from 100% to 20% in under 90 minutes, mark device status as degraded and
create a hardware replacement support ticket.

## Overheating and Crashes
Ensure BIOS and OS patches are current. Escalate persistent blue screens to Deskside Support.
""",
    "password_reset_procedure.md": """# Enterprise Password Reset Procedure
Category: password

## Self-Service Reset
Employees locked out of SSO must use the Corporate Identity Portal to reset their password.

## Verification Requirements
1. Complete MFA push verification via the registered authenticator app.
2. Choose a password of at least 14 characters with mixed case, numbers, and symbols.
3. If MFA device is lost, contact IT Security with manager verification.
""",
    "device_security_policy.md": """# Corporate Device Security Policy
Category: device

## Encryption and Compliance
All corporate laptops must maintain full-disk encryption (BitLocker or FileVault) and active EDR.

## Certificate Lifecycle
Device VPN and Wi-Fi certificates rotate every 90 days. Devices with expired certificates
are automatically blocked from internal networks until renewed.
""",
    "it_support_escalation_policy.md": """# IT Support Escalation Policy
Category: network

## Escalation Triggers
Escalate immediately to Tier 2 or IT Operations P1 when:
1. A high-priority incident blocks a client meeting within 60 minutes.
2. A production outage or suspected security breach is reported.
3. Automated diagnostic tools fail to reach enterprise systems.

## Manager Notification
Critical security and P1 incidents notify the employee's direct manager automatically.
""",
    "employee_access_policy.md": """# Employee Access and Permissions Policy
Category: access

## Role-Based Access Control (RBAC)
Access to internal tools such as SIEM, GitHub Enterprise, and production dashboards requires
department alignment and documented manager approval.

## Provisioning SLA
Standard read-only access requests are fulfilled within 1 business day after manager sign-off.
""",
    "network_troubleshooting.md": """# Enterprise Network Troubleshooting Guide
Category: network

## Wi-Fi and DNS Diagnostics
1. Verify the device is connected to Corp-Secure SSID rather than Guest Wi-Fi.
2. Flush local DNS cache and test internal gateway reachability.
3. If multiple employees in the same office report outages, log a Critical P1 network incident.
""",
    "incident_priority_guidelines.md": """# Incident Priority Guidelines
Category: network

## Priority Matrix
- Critical: Production down, security breach, or site-wide network outage.
- High: Urgent deadline or client meeting within 60 minutes blocked by VPN or access failure.
- Medium: Standard VPN, password, or degraded laptop issue with workaround available.
- Low: General software questions or non-urgent access requests.
""",
}


def main() -> None:
    out_dir = Path("data/documents")
    out_dir.mkdir(parents=True, exist_ok=True)
    for filename, content in DOCUMENTS.items():
        (out_dir / filename).write_text(content.strip() + "\n", encoding="utf-8")
    print(f"Generated {len(DOCUMENTS)} enterprise documents in {out_dir}")


if __name__ == "__main__":
    main()