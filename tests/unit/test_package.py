"""Smoke test to verify package installation and importability."""

import opsgraph


def test_package_version() -> None:
    assert opsgraph.__version__ == "0.1.0"