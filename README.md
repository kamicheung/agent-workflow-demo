# Agentic Delivery Harness

Public portfolio demo: **Planner → Generator → Evaluator** with preflight, policies, artifacts, provenance, and a trace dashboard.

<table align="center">
  <tr>
    <td><img src="docs/screenshots/preflight-stage-inspector.png" alt="Preflight stage — recipe, policies, and deterministic checks" width="300" /></td>
    <td><img src="docs/screenshots/generator-stage-inspector.png" alt="Generator stage — prompts, tool calls, and generated files" width="300" /></td>
    <td><img src="docs/screenshots/demo-dashboard.png" alt="Passed run — report stage, timeline, and provenance" width="300" /></td>
  </tr>
  <tr>
    <td align="center"><sub>Preflight — recipe, policies, checks</sub></td>
    <td align="center"><sub>Generator — prompt, tools, files</sub></td>
    <td align="center"><sub>Report — verdict, timeline, provenance</sub></td>
  </tr>
</table>

> This demo intentionally uses fewer LLM steps and more deterministic gates, because production agent systems should minimize unverifiable model calls and rely on policy, tests, and traceable artifacts for trust.

## Quickstart (local, mock LLM — no OpenAI key needed)

```bash
# Backend
cd backend
python3.12 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
export MOCK_LLM=true
pytest -q
harness-dev

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000), paste the example prompt, click **Run harness**.

Or use the helper script (runs tests first):

```bash
chmod +x scripts/dev.sh
./scripts/dev.sh
```

## Architecture

```
Preflight (deterministic)
  → Planner (LLM → spec + sprint contract)
  → Generator (LLM + tools → code)
  → Evaluator (ruff, pytest, policy, artifacts)
  → Report (template + provenance)
```

Optional: **1 bounded retry** Generator ← Evaluator on failure.

## API

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Health check |
| POST | `/api/runs` | `{ "request": "..." }` |
| GET | `/api/runs/{id}` | Run status + checklist + artifacts |
| GET | `/api/runs/{id}/trace` | Event timeline |
| GET | `/api/runs/{id}/provenance` | Final provenance JSON |

## Tests

```bash
cd backend && source .venv/bin/activate && pytest -v
```

8 tests: harness graph, policies, API poll, retry, fail path.

## Docker

```bash
docker compose up --build
```

API: `:8000` · UI: `:3000` (uses `MOCK_LLM=true`).

## Real OpenAI mode

```bash
export OPENAI_API_KEY=sk-...
export MOCK_LLM=false
```

## Documentation

See [docs/INDEX.md](docs/INDEX.md) for full design docs, internal platform mapping, and implementation plan.

Sample traces: [docs/sample-traces/](docs/sample-traces/)

## What this demonstrates

- Multi-stage orchestration (LangGraph)
- File-based handoffs (`handoffs/spec.json`, `sprint_contract.json`)
- Policy gates (feedforward + deterministic checks)
- Tool invocation (`file_write`, ruff, pytest)
- Provenance artifacts (`.ai/provenance.json`)
- Ops-style trace dashboard (checklist, artifacts, timeline)

## What this is not

Not a copy of internal Jira/Cursor/Oban pipelines — same **harness patterns**, public-safe domain.
