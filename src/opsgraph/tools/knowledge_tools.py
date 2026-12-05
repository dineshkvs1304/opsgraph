"""Internal IT knowledge and troubleshooting step lookup tools."""

from typing import Any

_TROUBLESHOOTING_RUNBOOKS: dict[str, dict[str, Any]] = {
    "vpn": {
        "title": "Enterprise VPN Troubleshooting Policy",
        "steps": [
            "Verify internet connectivity outside the corporate VPN.",
            (
                "Check whether the device VPN certificate is valid in the "
                "Corporate Certificate Portal."
            ),
            (
                "If the certificate is expired, trigger 'Renew Device Certificate' "
                "and restart the VPN client."
            ),
            (
                "If an urgent client meeting is within 60 minutes, "
                "escalate to IT Operations P1 queue."
            ),
        ],
    },
    "password": {
        "title": "Enterprise Password Reset Procedure",
        "steps": [
            "Navigate to the corporate SSO self-service portal.",
            "Complete MFA verification using the registered authenticator app.",
            "Set a new password meeting the 14-character complexity policy.",
        ],
    },
    "device": {
        "title": "Corporate Laptop Troubleshooting Manual",
        "steps": [
            "Run the built-in corporate hardware diagnostic utility.",
            "Verify OS patches and battery health status.",
            "Create a hardware support ticket if status is degraded.",
        ],
    },
    "access": {
        "title": "Employee Access & Permissions Policy",
        "steps": [
            "Confirm the employee's department and manager approval.",
            "Submit an RBAC entitlement request referencing the target application.",
        ],
    },
}


def search_internal_knowledge(query: str, top_k: int = 3) -> dict[str, Any]:
    """Search internal IT runbooks matching the query keywords."""
    query_lower = query.lower()
    matches: list[dict[str, Any]] = []
    for key, runbook in _TROUBLESHOOTING_RUNBOOKS.items():
        if key in query_lower or any(
            word in runbook["title"].lower() for word in query_lower.split()
        ):
            matches.append({"category": key, "title": runbook["title"], "steps": runbook["steps"]})

    return {
        "query": query,
        "count": len(matches[:top_k]),
        "results": matches[:top_k],
    }


def get_troubleshooting_steps(category: str) -> dict[str, Any]:
    """Return structured troubleshooting steps for a known IT issue category."""
    key = category.lower().strip()
    runbook = _TROUBLESHOOTING_RUNBOOKS.get(key)
    if runbook is None:
        return {"found": False, "error": f"No troubleshooting runbook for category '{category}'."}
    return {
        "found": True,
        "category": key,
        "title": runbook["title"],
        "steps": runbook["steps"],
    }