# Architecture

Last updated: 2026-06-17

## System diagram

```mermaid
flowchart TB
    subgraph UI["React UI (Vite)"]
        RunPanel[Run panel — prompt + trigger]
        TracePanel[Trace panel — checklist, artifacts, timeline]
    end

    subgraph API["FastAPI"]
        POST["POST /api/runs"]
        SSE["GET /api/runs/{id}/stream"]
        GET["GET /api/runs/{id}"]
        TRACE["GET /api/runs/{id}/trace"]
        ART["GET /api/runs/{id}/artifacts"]
    end

    subgraph Graph["LangGraph Orchestrator"]
        PF[Preflight]
        PL[Planner]
        GEN[Generator]
        EV[Evaluator]
        RP[Report]
    end

    subgraph Tools["Tools"]
        FR[file_read]
        FW[file_write]
        RUFF[run_ruff]
        PYTEST[run_pytest]
        POL[policy_check]
    end

    subgraph WS["Workspace per run"]
        MAN[run_manifest.json]
        PROV[.ai/provenance.json]
        HO[handoffs/spec.json + sprint_contract.json]
        CODE[app/ + tests/]
        ARTIF[artifacts/validation_report.json]
    end

    UI --> API
    API --> Graph
    PF --> PL --> GEN --> EV --> RP
    GEN --> Tools
    EV --> Tools
    Graph --> WS
```

## Runtime flow

```mermaid
stateDiagram-v2
    [*] --> Preflight
    Preflight --> Planner: gates pass
    Preflight --> Failed: gates fail
    Planner --> Generator: spec + contract written
    Generator --> Evaluator: code written
    Evaluator --> Report: pass
    Evaluator --> Generator: fail, retry_count < 1
    Evaluator --> Failed: fail, no retries left
    Report --> [*]
    Failed --> [*]
```

## Node summary

| Node | LLM? | Tools? | Responsibility |
|------|------|--------|----------------|
| **Preflight** | No | Optional policy load | Request validation, recipe/policy resolve, workspace init, manifest |
| **Planner** | Yes (1 call) | No | Write `spec.json` + `sprint_contract.json` |
| **Generator** | Yes (1+ calls) | Yes | Read handoffs, generate code via `file_write` |
| **Evaluator** | No | Yes | Schema, policy, ruff, pytest, artifact completeness — **pass/fail authority** |
| **Report** | No (template) | No | Human summary from structured state + provenance |

### Optional: Review (LLM)

Advisory only. Compares generated code to `sprint_contract.json`. May recommend retry. **Never overrides** failed ruff/pytest/artifact checks.

## Retry policy

- **Max 1 retry:** Evaluator fail → Generator → Evaluator again
- Retry does not skip Preflight or re-run Planner unless explicitly designed later
- Deterministic Evaluator always runs after retry

## Stack

| Layer | Technology |
|-------|------------|
| API | FastAPI, Pydantic v2, SSE |
| Orchestration | LangGraph |
| LLM | OpenAI API (default `gpt-4o-mini` for cost) |
| Frontend | React, TypeScript, Vite, Tailwind |
| HTTP client | fetch + EventSource |
| Persistence | SQLite or Postgres (runs + events); in-memory OK for v0 |
| Packaging | Docker Compose (optional) |

## Proposed repo layout (when implemented)

```
agent-workflow-demo/
├── README.md
├── docs/                          # this folder
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/runs.py
│   │   ├── graph/
│   │   │   ├── builder.py
│   │   │   ├── state.py
│   │   │   └── nodes/
│   │   ├── agents/schemas/
│   │   ├── tools/
│   │   ├── policies/
│   │   ├── recipes/
│   │   ├── tracing/
│   │   └── workspace/
│   ├── tests/
│   └── pyproject.toml
├── frontend/
│   └── src/
├── docs/sample-traces/
└── docker-compose.yml
```

## API surface

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/runs` | `{ "request": "..." }` → `{ "run_id", "status" }` |
| `GET` | `/api/runs/{id}` | Run metadata + final state |
| `GET` | `/api/runs/{id}/stream` | SSE event stream |
| `GET` | `/api/runs/{id}/trace` | Full event list |
| `GET` | `/api/runs/{id}/artifacts` | Generated files + handoffs |
| `GET` | `/api/runs/{id}/provenance` | Final provenance JSON |
| `GET` | `/api/recipes` | Recipe metadata for UI labels |

## Event types (trace stream)

```json
{
  "type": "preflight_started | preflight_check | node_started | node_completed | tool_invoked | structured_output | policy_result | evaluator_verdict | retry_scheduled | error | run_completed",
  "run_id": "uuid",
  "node": "planner | generator | evaluator | ...",
  "timestamp": "ISO8601",
  "payload": {}
}
```

## LangGraph state (conceptual)

```python
class HarnessState(TypedDict):
    run_id: str
    user_request: str
    status: Literal["pending", "running", "completed", "failed"]
    current_node: str
    retry_count: int
    workspace_path: str
    plan: dict | None          # spec.json content
    sprint_contract: dict | None
    generated_files: list[str]
    evaluator_verdict: dict | None
    events: list[dict]         # append-only trace
```

## Port matrix (local dev)

| Service | Port |
|---------|------|
| FastAPI | 8000 |
| React dev | 5173 |
| Postgres (optional) | 5432 |

## Design principles

1. **Behavior-preserving contracts** — artifact paths and gate semantics are explicit
2. **File handoffs between stages** — agents read/write JSON files, not endless chat context
3. **Deterministic gates own trust** — LLM steps propose; Evaluator disposes
4. **Observable by default** — every stage emits trace events
5. **Lite scope** — one domain, one recipe, one retry max
