# Implementation Plan

Last updated: 2026-06-17

**Status:** Implemented (v0.1) — see project [README.md](../README.md).

Estimated effort: **6–7 focused days** for a strong portfolio piece.

---

## Phase 0 — Scaffold (0.5 day)

- [ ] Create `backend/` and `frontend/` directories
- [ ] `pyproject.toml` — FastAPI, LangGraph, OpenAI, Pydantic, uvicorn, pytest
- [ ] `frontend/` — Vite React TS + Tailwind
- [ ] `.env.example` — `OPENAI_API_KEY`, `DATABASE_URL` (optional)
- [ ] Root README links to `docs/`
- [ ] `docker-compose.yml` skeleton (api, frontend; postgres optional)

**Exit criteria:** `uvicorn` starts; React dev server starts; health endpoint returns 200.

---

## Phase 1 — Graph core (1.5 days)

- [ ] `HarnessState` TypedDict + Pydantic agent schemas (`SpecOutput`, `GeneratorOutput`)
- [ ] LangGraph builder: preflight → planner → generator → evaluator → report
- [ ] Conditional edge: evaluator fail + retry_count < 1 → generator
- [ ] In-memory trace emitter (list on state)
- [ ] Mock OpenAI responses for unit tests
- [ ] Tests: graph compiles; preflight fail stops early; retry once then fail

**Exit criteria:** Run graph in test with mocked LLM; events appended in order.

---

## Phase 2 — Tools, workspace, policies (1 day)

- [ ] Workspace manager — create `workspace/{run_id}/`
- [ ] Tools: `file_read`, `file_write`, `run_ruff`, `run_pytest`, `policy_check`
- [ ] Policy YAML files + schema validator
- [ ] Recipe YAML loader (metadata only)
- [ ] Writers: `run_manifest.json`, handoffs, `validation_report.json`, provenance
- [ ] Minimal FastAPI scaffold template copied into workspace before Generator

**Exit criteria:** Integration test with mocked LLM writes files; evaluator runs ruff/pytest.

---

## Phase 3 — FastAPI + streaming (1 day)

- [ ] `POST /api/runs` — spawn graph in background task
- [ ] `GET /api/runs/{id}/stream` — SSE from trace emitter
- [ ] `GET /api/runs/{id}`, `/trace`, `/artifacts`, `/provenance`
- [ ] Optional: SQLite/Postgres persistence for runs + events
- [ ] Alembic migration if Postgres

**Exit criteria:** curl trigger + SSE receives events through completion.

---

## Phase 4 — React UI (1.5 days)

- [ ] RunPanel + example prompts
- [ ] useRunStream hook
- [ ] WorkflowGraph + StageChecklist
- [ ] ArtifactPanel + ExecutionTimeline
- [ ] ProvenanceViewer + FinalOutput
- [ ] Basic styling (dark theme optional, match internal ops aesthetic)

**Exit criteria:** End-to-end UI run against local API.

---

## Phase 5 — Portfolio polish (1 day)

- [ ] README: quickstart, architecture, design decisions, limitations
- [ ] `docs/sample-traces/run-pass.json` and `run-fail.json`
- [ ] `docs/screenshots/` (4 images)
- [ ] GitHub Actions: lint + pytest on backend
- [ ] Docker Compose one-command up

**Exit criteria:** New clone can run demo in <10 minutes following README.

---

## Phase 6 — Optional stretch

- [ ] Review LLM node (advisory)
- [ ] Replay mode from sample traces
- [ ] One Playwright smoke test in Evaluator
- [ ] `make demo` offline script

---

## Build order (dependencies)

```
Phase 0 → Phase 1 → Phase 2 → Phase 3 → Phase 4 → Phase 5
                              ↘ Phase 6 anytime after Phase 3
```

---

## v1 scope lock

**In v1:**

- 4 graph nodes + template report
- 2 LLM calls (planner, generator)
- 1 retry max
- FastAPI feedback endpoint demo domain
- Ops-style trace UI

**Not in v1:**

- Jira, git, Cursor, Oban
- Multi-run queue dashboard
- Fifth LLM “reviewer agent” as gate
- Multi-hour / multi-sprint loops

---

## Environment variables

| Variable | Required | Default |
|----------|----------|---------|
| `OPENAI_API_KEY` | Yes | — |
| `OPENAI_MODEL` | No | `gpt-4o-mini` |
| `DATABASE_URL` | No | in-memory |
| `WORKSPACE_ROOT` | No | `./workspace` |
| `LOG_LEVEL` | No | `info` |

---

## Definition of done (portfolio)

1. Hiring manager understands architecture in 5 minutes
2. One command starts the stack
3. Demo prompt completes with passing provenance
4. Documented fail trace shows evaluator catching missing artifact
5. Code reads as production-minded (types, tests, clear modules)
