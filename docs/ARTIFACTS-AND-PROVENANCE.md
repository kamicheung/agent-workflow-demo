# Artifacts and Provenance

Last updated: 2026-06-17

Contract-driven execution: stages communicate via **files on disk**, not ad-hoc chat memory. Evaluator and UI scan these paths.

---

## Artifact registry

| Key | Path | Written by | Read by |
|-----|------|------------|---------|
| `run_manifest` | `run_manifest.json` | Preflight | Report, provenance |
| `provenance` | `.ai/provenance.json` | Preflight (draft), Report (final) | UI, API |
| `spec` | `handoffs/spec.json` | Planner | Generator, Evaluator, Review |
| `sprint_contract` | `handoffs/sprint_contract.json` | Planner | Generator, Evaluator |
| `generator_notes` | `handoffs/generator_notes.json` | Generator (optional) | Report |
| `validation_report` | `artifacts/validation_report.json` | Evaluator | Report, provenance, UI |

---

## `run_manifest.json`

Written at **Preflight** (start of run).

```json
{
  "run_id": "550e8400-e29b-41d4-a716-446655440000",
  "recipe_id": "fastapi_feature_v1",
  "policy_ids": ["architecture_policy_v1", "code_quality_policy_v1"],
  "user_request_preview": "Build a FastAPI endpoint that accepts customer feedback...",
  "user_request_hash": "sha256:abc123...",
  "workspace_path": "workspace/550e8400-e29b-41d4-a716-446655440000",
  "started_at": "2026-06-17T12:00:00Z",
  "preflight_checks": [
    {"id": "request_schema", "status": "passed"},
    {"id": "recipe_resolved", "status": "passed"},
    {"id": "policy_schema_valid", "status": "passed"}
  ]
}
```

---

## `.ai/provenance.json`

**Draft** at Preflight (run identity). **Finalized** at Report (postflight results).

```json
{
  "run_id": "550e8400-e29b-41d4-a716-446655440000",
  "recipe_id": "fastapi_feature_v1",
  "policy_versions": {
    "architecture_policy_v1": "1.0.0",
    "code_quality_policy_v1": "1.0.0"
  },
  "handoffs": {
    "spec": "handoffs/spec.json",
    "sprint_contract": "handoffs/sprint_contract.json"
  },
  "agent_outputs": {
    "planner": {"schema": "SpecOutput", "valid": true},
    "generator": {"schema": "GeneratorOutput", "valid": true}
  },
  "files_generated": [
    "app/main.py",
    "app/models.py",
    "tests/test_feedback.py"
  ],
  "postflight": {
    "artifact_completeness": "passed",
    "schema_checks": "passed",
    "policy_checks": "passed",
    "ruff": {"exit_code": 0},
    "pytest": {"exit_code": 0}
  },
  "retry_count": 0,
  "verdict": "passed",
  "started_at": "2026-06-17T12:00:00Z",
  "finished_at": "2026-06-17T12:02:30Z"
}
```

Internal analogue: `DeveloperWorker.maybe_write_provenance/3` + post-run validation metadata.

---

## `handoffs/spec.json`

See [HARNESS-MODEL.md](HARNESS-MODEL.md#2-planner-llm). Validated against Pydantic `SpecOutput`.

---

## `handoffs/sprint_contract.json`

Evaluator **must** enforce this file. Defines acceptance criteria before generation completes.

Key sections:

- `must_have.files` — artifact completeness check
- `must_have.endpoints` — architecture policy input
- `evaluator.commands` — ruff/pytest invocation
- `evaluator.required_artifacts` — includes `validation_report.json`

---

## `artifacts/validation_report.json`

```json
{
  "verdict": "failed",
  "checks": [
    {
      "id": "artifact_completeness",
      "status": "failed",
      "detail": "Missing tests/test_feedback.py"
    },
    {
      "id": "ruff",
      "status": "skipped",
      "reason": "prior check failed"
    }
  ],
  "retry_recommended": true,
  "evaluated_at": "2026-06-17T12:01:45Z"
}
```

Internal analogue: postflight gates in `DeveloperWorker` (`validate_workflow_execution`, `validate_dependency_policy`, etc.).

---

## Policy files

### `policies/policy_schema_v1.yaml`

Schema template for policy files (simplified from internal `agent_elixir/policies/policy_schema_v1.yaml`):

```yaml
schema_version: "1.0"
kind: "agentic_policy"
id: "example_policy_v1"
name: "Example policy"
defaults: {}
command_policy:
  forbidden_commands: []
  blocked_patterns: []
file_policy:
  protected_files: []
  allow_protected_file_changes: false
evidence_policy:
  required_artifacts: []
env_preflight:
  required_env: []
verification:
  commands: []
  pass_criteria:
    require_all_commands_success: true
    fail_on_missing_artifact: true
```

### `policies/architecture_policy_v1.yaml`

Example rules:

- Must define Pydantic request model
- Must register APIRouter or app route for contract endpoints
- Must reference SQLAlchemy or equivalent DB layer when contract mentions Postgres

### `policies/code_quality_policy_v1.yaml`

Example rules:

- Blocked patterns: `eval(`, `exec(`, hardcoded `sk-` API keys
- Required: at least one file under `tests/`
- Protected files: none in demo (or block `.env` writes)

---

## Policy: two mechanisms

Mirrors internal platform:

| Mechanism | When | How |
|-----------|------|-----|
| **Feedforward** | Before/during Generator | Policy text injected into prompt |
| **Feedback** | Evaluator | `policy_check` tool scans files + outputs |

Both should appear in trace events (`policy_result`).

---

## UI artifact scan

Evaluator/API exposes scan result (internal analogue: `OpsJobDetail.scan_artifacts/1`):

```json
{
  "artifacts": [
    {"key": "spec", "relative_path": "handoffs/spec.json", "present": true, "size_bytes": 842},
    {"key": "sprint_contract", "relative_path": "handoffs/sprint_contract.json", "present": true, "size_bytes": 512},
    {"key": "validation_report", "relative_path": "artifacts/validation_report.json", "present": false, "size_bytes": null},
    {"key": "provenance", "relative_path": ".ai/provenance.json", "present": true, "size_bytes": 1204}
  ]
}
```

---

## Sample traces (to add at implementation)

```
docs/sample-traces/
├── run-pass-feedback-api.json      # full event list
├── run-fail-missing-test.json      # evaluator catches missing file
└── README.md                       # how to replay in UI (future)
```

---

## Stage checklist (API shape for UI)

Internal analogue: `OpsJobDetail.stage_checklist/4`

```json
{
  "stage_checklist": [
    {"name": "preflight", "status": "done"},
    {"name": "planner", "status": "done"},
    {"name": "generator", "status": "active"},
    {"name": "evaluator", "status": "pending"},
    {"name": "report", "status": "pending"}
  ],
  "current_stage": "generator"
}
```

Status values: `done` | `active` | `pending` | `failed`
