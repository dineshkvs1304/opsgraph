# OpsGraph

OpsGraph is a local IT operations automation platform built with Python, LangGraph, MCP, ChromaDB, RDFLib, FastAPI, SQLite, and Streamlit.

When an employee submits an IT support request (for example, a broken VPN right before a client call), OpsGraph classifies the issue, pulls relevant policies through RAG, checks organizational rules in an RDF graph, queries enterprise records over MCP, decides whether to guide, ticket, or escalate, and records the full execution trace.

Everything runs locally without Docker. By default, the app uses a deterministic mock LLM provider so the API, dashboard, and full test suite run offline with no API keys.

## Architecture

```mermaid
flowchart TD
    UI[Streamlit Operations Dashboard<br/>8 Tabs] --> API[FastAPI REST API<br/>/api/v1/*]
    API --> LG[LangGraph StateGraph]

    subgraph Workflow [Agent Workflow]
        C[classify_request] --> E[extract_entities]
        C -- out_of_scope --> OOS[reject_out_of_scope]
        E --> RAG[retrieve_knowledge]
        RAG --> ONT[query_ontology]
        ONT --> PLAN[plan_tools]
        PLAN --> EXEC[execute_tools]
        EXEC --> DEC[decide_next_action]
        DEC -- normal --> GEN[generate_response]
        DEC -- missing_info --> CLR[request_clarification]
        DEC -- tool_error --> FAIL[handle_tool_failure]
        GEN --> EVAL[evaluate_result]
        CLR --> EVAL
        FAIL --> EVAL
        OOS --> EVAL
    end

    LG --> C
    RAG <--> CHROMA[(ChromaDB<br/>IT Policies)]
    ONT <--> RDF[(RDFLib Graph<br/>OWL + SPARQL)]
    EXEC <--> MCP[MCP Client & Server<br/>11 Tools over stdio]
    MCP <--> DB[(SQLite<br/>SQLAlchemy 2.0)]
    GEN <--> LLM[LLMProvider<br/>Mock / OpenAI-Compatible]
```

## How the Layers Fit Together

- **Ontology (`RDFLib` + `SPARQL`)**: Stores deterministic organizational facts and policy rules (`Issue requiresPolicy Policy`, `Employee reportsTo Manager`, `Employee ownsDevice Device`). Domain and range validation catches invalid relationships before they affect queries.
- **RAG (`ChromaDB`)**: Indexes unstructured IT manuals and troubleshooting runbooks. Supports both fixed-size and section-aware Markdown chunking, deterministic SHA-256 chunk IDs for duplicate-free re-ingestion, and metadata category filtering.
- **MCP (`FastMCP` over `stdio`)**: Exposes 11 enterprise tools (employee directory, device/VPN diagnostics, ticket management, and internal runbooks) behind a real protocol boundary, called by an async client with timeouts and bounded retries.
- **LLM Providers (`LLMProvider`)**: Keeps response synthesis behind a small interface so the same workflow runs deterministically in `mock` mode for local development and CI, or against an OpenAI-compatible endpoint when configured.
- **Evaluation & Regression Gate**: Includes 32 labeled golden test cases covering VPN, device, password, access, network, software, missing-context, and out-of-scope requests, with automated threshold checks in GitHub Actions.

## Repository Layout

```text
OpsGraph/
├── src/opsgraph/
│   ├── agents/          # LangGraph state, routing, nodes, compiled graph
│   ├── api/             # FastAPI app, v1 routes, Pydantic v2 schemas
│   ├── database/        # SQLAlchemy 2.0 models, repositories, seed helper
│   ├── evaluation/      # 32 golden cases, metrics, evaluator, regression gate
│   ├── frontend/        # 8-tab Streamlit operations dashboard
│   ├── knowledge/       # Ingestion, dual chunking, embeddings, ChromaDB, RDFLib ontology
│   ├── observability/   # Structured JSON logging
│   ├── providers/       # Mock and OpenAI-compatible LLM providers
│   └── tools/           # MCP server (11 tools) and async MCP client
├── data/documents/      # Sample enterprise IT policies and runbooks
├── scripts/             # DB seeding, sample doc generation, retrieval benchmark
├── tests/               # Unit, integration, and golden evaluation suites
└── .github/workflows/   # GitHub Actions CI (ruff, mypy, pytest + coverage)
```

## Setup (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

Seed the local SQLite database and generate the sample IT policy documents:

```powershell
python scripts\seed_db.py
python scripts\create_sample_docs.py
```

## Running Locally

Start the FastAPI backend in one terminal:

```powershell
uvicorn opsgraph.api.main:app --reload
```

Interactive Swagger docs are available at `http://127.0.0.1:8000/docs`.

Start the Streamlit dashboard in a second terminal:

```powershell
streamlit run src\opsgraph\frontend\app.py
```

The dashboard opens at `http://localhost:8501`.

## API Endpoints

| Method | Path | Purpose |
| :--- | :--- | :--- |
| `GET` | `/health`, `/api/v1/health` | Service health and active provider mode |
| `POST` | `/api/v1/requests` | Create a new support request |
| `POST` | `/api/v1/requests/{request_id}/execute` | Run the LangGraph workflow for a request |
| `GET` | `/api/v1/requests/{request_id}` | Fetch stored request and response |
| `GET` | `/api/v1/requests/{request_id}/trace` | Fetch node-by-node execution trace and tool calls |
| `GET` | `/api/v1/requests/{request_id}/evaluation` | Fetch per-request runtime metrics |
| `GET` | `/api/v1/tools` | List all 11 registered MCP tools |
| `GET` | `/api/v1/knowledge/search` | Semantic search over ChromaDB policies |
| `POST` | `/api/v1/knowledge/ingest` | Trigger incremental document ingestion |
| `GET` | `/api/v1/evaluations/latest` | Run or fetch the 32-case golden evaluation summary |

## Configuration

Copy `.env.example` to `.env` to override defaults:

| Variable | Default | Description |
| :--- | :--- | :--- |
| `OPSGRAPH_LLM_PROVIDER` | `mock` | `mock` for offline deterministic mode, or `openai` for a real endpoint |
| `OPSGRAPH_LLM_API_KEY` | *(empty)* | Required only when `OPSGRAPH_LLM_PROVIDER=openai` |
| `OPSGRAPH_DATABASE_URL` | `sqlite:///data/opsgraph.db` | SQLAlchemy database connection string |
| `OPSGRAPH_LOG_LEVEL` | `INFO` | Structured JSON log level |

## Tests, Linting & Benchmarks

```powershell
pytest --cov=opsgraph --cov-report=term-missing
ruff check src tests scripts
mypy src tests scripts
```

Run the 2x2 chunking vs. embedding retrieval benchmark (`Precision@3`, `Recall@3`, `MRR`, latency):

```powershell
python scripts\run_retrieval_experiment.py
```

## License

MIT