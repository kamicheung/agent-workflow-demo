# UI and Trace

Last updated: 2026-06-17

## Design intent

**Not** a LangSmith clone. **Not** the internal full ops dashboard.

A **single-page** React app with two panels, borrowing the most impressive patterns from internal `orchestrator_elixir` ops job detail:

- Stage checklist (✅ ▶️ ⬜ ❌)
- Artifacts present/missing
- Event timeline
- Provenance JSON viewer

Plus a simple workflow strip for Planner → Generator → Evaluator.

Internal reference: `orchestrator_elixir/lib/orchestrator_elixir/dashboard_html.ex`, `ops_job_detail.ex`

Product UI reference (lighter): `phoenix_server_elixir/lib/phoenix_server_elixir_web/live/pipeline_chat_live.ex`

---

## Layout

```
┌──────────────────────────────────────────────────────────────────┐
│  Agentic Delivery Harness                                        │
├──────────────────────────────────────────────────────────────────┤
│  [ Textarea: describe what to build... ]  [ Run ]                │
│  Example prompts: Feedback API | Health + DB                     │
├─────────────────────────────┬────────────────────────────────────┤
│  WORKFLOW                     │  TRACE                             │
│                               │                                    │
│  ○ Preflight                  │  Stage checklist                   │
│  ○ Planner                    │  ✅ preflight                      │
│  ● Generator  ← active        │  ✅ planner                        │
│  ○ Evaluator                  │  ▶️ generator                      │
│  ○ Report                     │  ⬜ evaluator                      │
│                               │  ⬜ report                         │
│                               │                                    │
│                               │  Artifacts                         │
│                               │  spec.json          present        │
│                               │  sprint_contract    present        │
│                               │  validation_report  missing        │
│                               │  provenance.json    present        │
│                               │                                    │
│                               │  Timeline (scroll)                 │
│                               │  12:00:01 preflight_check passed   │
│                               │  12:00:02 node_started planner     │
│                               │  12:00:04 structured_output ...    │
│                               │  12:00:10 tool_invoked file_write  │
├─────────────────────────────┴────────────────────────────────────┤
│  FINAL OUTPUT (when complete)                                    │
│  Verdict: passed | failed                                        │
│  Report summary + file tree + provenance link                    │
└──────────────────────────────────────────────────────────────────┘
```

---

## Components

| Component | Responsibility |
|-----------|----------------|
| `RunPanel` | Prompt input, example chips, submit |
| `WorkflowGraph` | Simple horizontal/vertical nodes; highlight `current_stage` |
| `StageChecklist` | Same semantics as internal ops checklist |
| `ArtifactPanel` | present/missing list from API |
| `ExecutionTimeline` | Append-only events from SSE or poll |
| `ProvenanceViewer` | Collapsible JSON viewer |
| `FinalOutput` | Verdict, report text, generated file preview |
| `useRunStream` | EventSource hook for `/api/runs/{id}/stream` |

---

## Data flow

```mermaid
sequenceDiagram
    participant U as User
    participant R as React
    participant A as FastAPI
    participant G as LangGraph

    U->>R: Submit prompt
    R->>A: POST /api/runs
    A->>G: start run async
    A-->>R: run_id
    R->>A: GET /api/runs/{id}/stream (SSE)
    loop events
        G-->>A: trace event
        A-->>R: SSE event
        R->>R: update checklist, timeline, artifacts
    end
    R->>A: GET /api/runs/{id}/artifacts
    A-->>R: files + verdict
```

Fallback: poll `GET /api/runs/{id}` every 2s if SSE unavailable (matches internal ops dashboard 2s job detail poll).

---

## Stage checklist rules

Mirror internal `OpsJobDetail.stage_checklist/4` logic:

- Stages before `current_stage` → `done`
- `current_stage` while run active → `active`
- Later stages → `pending`
- Run failed at stage X → X shows `failed`, prior stages `done`

Stages for UI labels:

1. `preflight`
2. `planner`
3. `generator`
4. `evaluator`
5. `report`

---

## Event timeline display

| Event type | UI treatment |
|------------|--------------|
| `preflight_check` | Gray row; expand for check id + status |
| `node_started` | Blue row; stage name |
| `structured_output` | Expandable JSON card |
| `tool_invoked` | Monospace; tool name + args summary |
| `policy_result` | Orange if warn, red if fail |
| `evaluator_verdict` | Green/red banner |
| `retry_scheduled` | Yellow warning |
| `run_completed` | Final state; stop stream |

---

## Tech stack

- Vite + React 18 + TypeScript
- Tailwind CSS
- EventSource for SSE
- Optional: TanStack Query for REST fetches

Workflow graph: simple CSS/SVG nodes first; React Flow only if needed.

---

## Screenshots plan (for README)

Save under `docs/screenshots/` when built:

1. `01-empty-state.png` — example prompt visible
2. `02-mid-run.png` — generator active, timeline populating
3. `03-passed.png` — verdict passed, artifacts all present
4. `04-failed.png` — evaluator failed, missing artifact highlighted

---

## Two UI audiences (internal lesson)

| Internal | Portfolio |
|----------|-----------|
| Product UI (Phoenix LiveView) — prompt + trigger | **Run panel** |
| Ops dashboard — engineers | **Trace panel** |

Combined into one page for portfolio simplicity.

---

## Future: replay mode

Load `docs/sample-traces/*.json` into timeline without calling OpenAI — useful for offline demos and CI screenshots.
