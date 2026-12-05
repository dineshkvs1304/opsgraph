"""Integration tests for all OpsGraph FastAPI REST endpoints."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from opsgraph.api.main import create_app


@pytest.fixture()
def api_client(tmp_path: Path) -> TestClient:
    db_file = tmp_path / "api_test.db"
    app = create_app(
        database_url=f"sqlite:///{db_file.as_posix()}",
        documents_dir=Path("data/documents"),
    )
    return TestClient(app)


def test_health_and_tools_endpoints(api_client: TestClient) -> None:
    r1 = api_client.get("/health")
    assert r1.status_code == 200
    assert r1.json()["status"] == "ok"

    r2 = api_client.get("/api/v1/health")
    assert r2.status_code == 200
    assert r2.json()["provider_mode"] == "mock"

    r3 = api_client.get("/api/v1/tools")
    assert r3.status_code == 200
    assert r3.json()["count"] == 11


def test_request_lifecycle_trace_and_evaluation(api_client: TestClient) -> None:
    create_resp = api_client.post(
        "/api/v1/requests",
        json={
            "employee_id": "EMP-1001",
            "message": (
                "My laptop VPN is not connecting. "
                "I have an important client meeting in 30 minutes."
            ),
        },
    )
    assert create_resp.status_code == 201
    request_id = create_resp.json()["request_id"]

    exec_resp = api_client.post(f"/api/v1/requests/{request_id}/execute")
    assert exec_resp.status_code == 200
    body = exec_resp.json()
    assert body["category"] == "vpn"
    assert body["priority"] == "high"
    assert body["action"] == "escalate"
    assert len(body["evidence"]) >= 1

    get_resp = api_client.get(f"/api/v1/requests/{request_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["status"] == "completed"

    trace_resp = api_client.get(f"/api/v1/requests/{request_id}/trace")
    assert trace_resp.status_code == 200
    assert len(trace_resp.json()["trace"]) == 9

    eval_resp = api_client.get(f"/api/v1/requests/{request_id}/evaluation")
    assert eval_resp.status_code == 200
    assert eval_resp.json()["evaluation"]["completed"] is True


def test_knowledge_search_ingest_and_latest_evaluation(api_client: TestClient) -> None:
    ingest_resp = api_client.post("/api/v1/knowledge/ingest")
    assert ingest_resp.status_code == 200
    assert ingest_resp.json()["total"] > 0

    search_resp = api_client.get("/api/v1/knowledge/search", params={"q": "VPN certificate"})
    assert search_resp.status_code == 200
    assert search_resp.json()["count"] >= 1

    latest_eval = api_client.get("/api/v1/evaluations/latest")
    assert latest_eval.status_code == 200
    assert latest_eval.json()["summary"]["total_cases"] == 32


def test_missing_request_returns_404_and_invalid_payload_returns_422(
    api_client: TestClient,
) -> None:
    assert api_client.get("/api/v1/requests/REQ-DOES-NOT-EXIST").status_code == 404
    assert api_client.post("/api/v1/requests", json={"message": "Hi"}).status_code == 422