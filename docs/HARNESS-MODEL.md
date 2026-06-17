# Harness Model

Last updated: 2026-06-17

## Pipeline

```
Preflight  (deterministic)
    ↓
Planner    (LLM → structured plan + sprint contract)
    ↓
Generator  (LLM + tools → code in workspace)
    ↓
Evaluator  (deterministic → pass/fail)
    ↓  (optional: 1× retry to Generator on fail)
Report     (template summary + provenance finalize)
```

## Vocabulary (harness engineering)

| Term | Meaning in this demo |
|------|---------------------|
| **Feedforward / guides** | Policies, sprint contract, spec — steer before/during generation |
| **Feedback / sensors** | Evaluator — observe after generation and force pass/fail |
| **Computational sensor** | ruff, pytest, file existence, JSON schema validation |
| **Inferential sensor** | Optional Review LLM — flags drift, does not own pass/fail |
| **Handoff** | JSON files in `handoffs/` consumed by next stage |
| **Golden path** | One documented demo prompt that passes all gates |

---

## 1. Preflight (deterministic)

Runs **before any LLM call**.

### Checks

1. Validate user request (Pydantic: min/max length, non-empty)
2. Resolve recipe (`fastapi_feature_v1.yaml`)
3. Load and validate policies against `policy_schema_v1.yaml`
4. Create workspace: `/tmp/runs/{run_id}/` or `./workspace/{run_id}/`
5. Write initial `run_manifest.json`
6. Optional env checks (API key present, etc.)

### Outputs

- `run_manifest.json`
- Trace events: `preflight_started`, `preflight_check` (per check)

### Fail behavior

Run stops immediately. No Planner/Generator invoked. UI shows which preflight check failed.

---

## 2. Planner (LLM)

Single structured call. **No tools.**

### Input

- User request
- Recipe metadata (domain hints)

### Output (written to disk)

**`handoffs/spec.json`**

```json
{
  "summary": "FastAPI feedback endpoint with Postgres persistence",
  "endpoints": [
    {"method": "POST", "path": "/feedback", "description": "Accept customer feedback"}
  ],
  "models": ["FeedbackCreate", "FeedbackRecord"],
  "assumptions": ["Using SQLAlchemy", "SQLite or Postgres via DATABASE_URL"],
  "risks": ["Migration not in scope for demo"]
}
```

**`handoffs/sprint_contract.json`**

```json
{
  "goal": "FastAPI feedback endpoint persisted to Postgres",
  "must_have": {
    "endpoints": ["POST /feedback"],
    "models": ["FeedbackCreate"],
    "files": ["app/main.py", "app/models.py", "tests/test_feedback.py"]
  },
  "evaluator": {
    "commands": ["ruff check .", "pytest -q"],
    "required_artifacts": ["artifacts/validation_report.json"]
  }
}
```

### Pydantic schema

`PlanOutput` / `SpecOutput` — validate LLM response before writing files.

---

## 3. Generator (LLM + tools)

### Input

- Reads `handoffs/spec.json` and `handoffs/sprint_contract.json`
- Policy feedforward text (from YAML — e.g. no secrets, required patterns)

### Tools

| Tool | Purpose |
|------|---------|
| `file_read` | Read scaffold or existing files |
| `file_write` | Write generated code |

Optional later: `search_docs` (bundled FastAPI snippets).

### Output

- Files under `app/`, `tests/`
- Optional `handoffs/generator_notes.json` (files touched, summary)
- Trace: `tool_invoked`, `structured_output`

### Policy feedforward

Inject policy constraints into Generator prompt (mirrors internal `PolicyLoader.instruction/3`):

- Forbidden patterns (e.g. `eval`, hardcoded API keys)
- Required file layout
- No-push / demo scope rules

---

## 4. Evaluator (deterministic — gate)

**This node owns pass/fail.** Not an LLM.

### Checks (in order)

1. **Artifact completeness** — all files in `sprint_contract.must_have.files` exist
2. **Schema validation** — handoff JSON still valid; Planner outputs present
3. **Architecture policy** — e.g. Pydantic models referenced, router exists
4. **Code quality policy** — regex/AST checks, no blocked patterns
5. **`ruff check .`** — exit code 0
6. **`pytest -q`** — exit code 0

### Output

**`artifacts/validation_report.json`**

```json
{
  "verdict": "passed",
  "checks": [
    {"id": "artifact_completeness", "status": "passed"},
    {"id": "ruff", "status": "passed", "exit_code": 0},
    {"id": "pytest", "status": "passed", "exit_code": 0}
  ],
  "retry_recommended": false
}
```

### Fail + retry

If verdict is `failed` and `retry_count < 1`:

- Increment retry_count
- Emit `retry_scheduled`
- Return to **Generator** with evaluator errors as context
- Re-run Evaluator after Generator completes

If still failed → run status `failed`, Report still runs with failure summary.

---

## 5. Optional Review (LLM — advisory)

Only if included. Runs **after** Evaluator or **before** retry decision.

- Compares code to `sprint_contract.json`
- Returns structured issues
- Can recommend retry
- **Cannot** set verdict to `passed` if Evaluator failed

Skip Review in v1 if time-constrained; Evaluator alone is sufficient for portfolio.

---

## 6. Report (template)

No LLM required. Template fills from state:

- User request
- Verdict (passed/failed)
- Files generated
- Link to provenance
- Evaluator check summary
- Retry count if any

Updates final **`/.ai/provenance.json`** with postflight results.

---

## Workspace layout per run

```
workspace/{run_id}/
├── run_manifest.json
├── .ai/
│   └── provenance.json
├── handoffs/
│   ├── spec.json
│   ├── sprint_contract.json
│   └── generator_notes.json      # optional
├── app/
│   ├── main.py
│   └── models.py
├── tests/
│   └── test_feedback.py
└── artifacts/
    └── validation_report.json
```

---

## Recipe (declarative metadata)

**`backend/recipes/fastapi_feature_v1.yaml`**

```yaml
id: fastapi_feature_v1
name: FastAPI Feature Delivery
description: Single-sprint API feature from natural language request
nodes:
  - preflight
  - planner
  - generator
  - evaluator
  - report
policies:
  - architecture_policy_v1
  - code_quality_policy_v1
handoffs:
  - handoffs/spec.json
  - handoffs/sprint_contract.json
required_artifacts:
  - artifacts/validation_report.json
max_retries: 1
```

Graph topology lives in LangGraph code; recipe is the human-readable contract (mirrors internal `agent_elixir/recipes/` direction).

---

## Demo prompts

### Happy path

> Build a FastAPI endpoint that accepts customer feedback (name, email, message) and stores it in Postgres.

### Failure demo (documented trace)

Same prompt but seed Generator with a stub that omits `tests/test_feedback.py` — Evaluator fails artifact completeness, optional retry, then final fail.

---

## README sentence (use verbatim)

> This demo intentionally uses fewer LLM steps and more deterministic gates, because production agent systems should minimize unverifiable model calls and rely on policy, tests, and traceable artifacts for trust.
