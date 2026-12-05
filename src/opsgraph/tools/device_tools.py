"""Corporate device inspection and VPN diagnostic tool implementations."""

from typing import Any

from sqlalchemy.orm import Session

from opsgraph.database import DeviceRepository


def get_device_details(
    session: Session,
    device_id: str | None = None,
    employee_id: str | None = None,
) -> dict[str, Any]:
    """Return device details by device_id or primary device for an employee_id."""
    repo = DeviceRepository(session)
    device = None
    if device_id:
        device = repo.get_by_id(device_id)
    elif employee_id:
        devices = repo.list_by_employee(employee_id)
        device = devices[0] if devices else None

    if device is None:
        return {"found": False, "error": "No matching corporate device found."}

    return {
        "found": True,
        "device_id": device.device_id,
        "employee_id": device.employee_id,
        "hostname": device.hostname,
        "os_version": device.os_version,
        "status": device.status,
        "vpn_status": device.vpn_status,
        "vpn_cert_valid": device.vpn_cert_valid,
    }


def check_device_status(session: Session, device_id: str) -> dict[str, Any]:
    """Check overall health status of a corporate device."""
    repo = DeviceRepository(session)
    device = repo.get_by_id(device_id)
    if device is None:
        return {"found": False, "error": f"Device '{device_id}' not found."}
    return {
        "found": True,
        "device_id": device.device_id,
        "hostname": device.hostname,
        "status": device.status,
        "os_version": device.os_version,
    }


def get_device_vpn_status(
    session: Session,
    device_id: str | None = None,
    employee_id: str | None = None,
) -> dict[str, Any]:
    """Inspect VPN connection state and certificate validity for a device."""
    details = get_device_details(session, device_id=device_id, employee_id=employee_id)
    if not details["found"]:
        return details
    return {
        "found": True,
        "device_id": details["device_id"],
        "hostname": details["hostname"],
        "vpn_status": details["vpn_status"],
        "vpn_cert_valid": details["vpn_cert_valid"],
        "diagnosis": (
            "VPN certificate is expired or invalid; renewal required."
            if not details["vpn_cert_valid"]
            else "VPN certificate is valid."
        ),
    }