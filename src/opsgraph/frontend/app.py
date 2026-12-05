"""Streamlit Operations Dashboard for OpsGraph."""

import os
from typing import Any

import httpx
import streamlit as st

from opsgraph.knowledge.ontology import build_enterprise_ontology, validate_ontology
from opsgraph.knowledge.ontology_queries import (
    query_employee_context,
    query_policies_for_issue,
)

API_BASE = os.getenv("OPSGRAPH_API_URL", "http://127.0.0.1:8000")


def _api_get(path: str, params: dict[str, Any] | None = None) -> dict[str, Any] | None:
    try:
        with httpx.Client(timeout=30.0) as client:
            resp = client.get(f"{API_BASE}{path}", params=params)
            resp.raise_for_status()
            data: dict[str, Any] = resp.json()
            return data
    except Exception as exc:
        st.error(f"API request failed ({path}): {exc}")
        return None


def _api_post(path: str, payload: dict[str, Any] | None = None) -> dict[str, Any] | None:
    try:
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(f"{API_BASE}{path}", json=payload)
            resp.raise_for_status()
            data: dict[str, Any] = resp.json()
            return data
    except Exception as exc:
        st.error(f"API request failed ({path}): {exc}")
        return None


def main() -> None:
    st.set_page_config(page_title="OpsGraph — Enterprise AI Ops", layout="wide")
    st.title("OpsGraph: Enterprise Agentic Workflow & Intelligence Platform")

    if "last_response" not in st.session_state:
        st.session_state["last_response"] = None
    if "request_history" not in st.session_state:
        st.session_state["request_history"] = []

    tabs = st.tabs(
        [
            "Operations Dashboard",
            "Submit IT Request",
            "Agent Execution Trace",
            "Knowledge Explorer",
            "MCP Tool Explorer",
            "Ontology Explorer",
            "Evaluation Dashboard",
            "System Health",
        ]
    )

    # 1. Operations Dashboard
    with tabs[0]:
        st.subheader("Operations Overview")
        history: list[dict[str, Any]] = st.session_state["request_history"]
        col1, col2, col3 = st.columns(3)
        col1.metric("Session Requests", len(history))
        col2.metric(
            "Escalations",
            sum(1 for r in history if r.get("action") == "escalate"),
        )
        col3.metric(
            "Completed",
            sum(1 for r in history if r.get("status") == "completed"),
        )
        if history:
            st.dataframe(
                [
                    {
                        "Request ID": r["request_id"],
                        "Category": r["category"],
                        "Priority": r["priority"],
                        "Action": r["action"],
                        "Status": r["status"],
                        "Provider": r["provider_mode"],
                    }
                    for r in history
                ],
                use_container_width=True,
            )
        else:
            st.info("Submit an IT request in the next tab to see live session metrics.")

    # 2. Submit IT Request
    with tabs[1]:
        st.subheader("Submit & Execute IT Support Request")
        with st.form("submit_request_form"):
            employee_id = st.text_input("Employee ID (optional)", value="EMP-1001")
            message = st.text_area(
                "Describe the IT issue",
                value=(
                    "My laptop VPN is not connecting. "
                    "I have an important client meeting in 30 minutes. Can you help?"
                ),
            )
            submitted = st.form_submit_button("Submit & Execute Workflow")

        if submitted:
            created = _api_post(
                "/api/v1/requests",
                {
                    "employee_id": employee_id.strip() or None,
                    "message": message.strip(),
                },
            )
            if created:
                req_id = created["request_id"]
                result = _api_post(f"/api/v1/requests/{req_id}/execute")
                if result:
                    st.session_state["last_response"] = result
                    st.session_state["request_history"].insert(0, result)
                    st.success(f"Executed {req_id} ({result['status']})")
                    st.markdown(f"**Category:** `{result['category']}` | "
                                f"**Priority:** `{result['priority']}` | "
                                f"**Action:** `{result['action']}`")
                    st.text_area("Grounded Response", value=result["response_text"], height=200)

    # 3. Agent Execution Trace
    with tabs[2]:
        st.subheader("LangGraph Execution Trace & Tool Calls")
        last = st.session_state.get("last_response")
        if last:
            st.markdown(f"**Request ID:** `{last['request_id']}`")
            st.markdown("#### Node Trace")
            st.json(last.get("trace", []))
            st.markdown("#### MCP Tool Calls")
            st.json(last.get("tool_calls", []))
            st.markdown("#### Retrieved Evidence (RAG + Ontology)")
            st.json(last.get("evidence", []))
        else:
            st.info("Execute a request first to inspect its LangGraph trace.")

    # 4. Knowledge Explorer
    with tabs[3]:
        st.subheader("ChromaDB RAG Knowledge Explorer")
        query = st.text_input("Search enterprise IT policies", value="VPN certificate expired")
        category = st.selectbox(
            "Filter by category",
            options=["", "vpn", "device", "password", "access", "network"],
        )
        col_a, col_b = st.columns(2)
        if col_a.button("Search Knowledge Base"):
            params: dict[str, Any] = {"q": query, "top_k": 5}
            if category:
                params["category"] = category
            data = _api_get("/api/v1/knowledge/search", params=params)
            if data:
                st.write(f"Found {data['count']} matching chunk(s):")
                for item in data["results"]:
                    with st.expander(f"{item['title']} (score: {item['score']})"):
                        st.write(item["content"])
                        st.caption(f"Source ID: {item['source_id']}")
        if col_b.button("Trigger Incremental Ingest"):
            stats = _api_post("/api/v1/knowledge/ingest")
            if stats:
                st.json(stats)

    # 5. MCP Tool Explorer
    with tabs[4]:
        st.subheader("Registered MCP Enterprise Tools")
        tools_data = _api_get("/api/v1/tools")
        if tools_data:
            st.write(f"Total registered tools: **{tools_data['count']}**")
            st.table(tools_data["tools"])

    # 6. Ontology Explorer
    with tabs[5]:
        st.subheader("Enterprise RDF/OWL Ontology & SPARQL Explorer")
        graph = build_enterprise_ontology()
        violations = validate_ontology(graph)
        st.write(
            f"Loaded **{len(graph)}** RDF triples | "
            f"Validation violations: **{len(violations)}**"
        )
        issue_query = st.text_input("Query policies for issue label", value="vpn")
        if st.button("Run SPARQL Policy Query"):
            st.json(query_policies_for_issue(graph, issue_query))
        emp_query = st.text_input("Query employee graph context", value="EMP-1001")
        if st.button("Run SPARQL Employee Query"):
            st.json(query_employee_context(graph, emp_query))

    # 7. Evaluation Dashboard
    with tabs[6]:
        st.subheader("Golden Dataset Evaluation Metrics (32 Cases)")
        if st.button("Load / Run Latest Golden Evaluation"):
            eval_data = _api_get("/api/v1/evaluations/latest")
            if eval_data:
                summary = eval_data["summary"]
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Cases", summary["total_cases"])
                c2.metric("Classification Acc", f"{summary['classification']['accuracy']:.1%}")
                c3.metric("Routing Acc", f"{summary['workflow']['routing_accuracy']:.1%}")
                c4.metric("Groundedness", f"{summary['response']['groundedness']:.1%}")
                st.json(summary)

    # 8. System Health
    with tabs[7]:
        st.subheader("System Health & Provider Status")
        if st.button("Check Backend Health"):
            health = _api_get("/api/v1/health")
            if health:
                st.success("FastAPI backend is healthy.")
                st.json(health)


if __name__ == "__main__":
    main()