# Internal Platform Mapping

Last updated: 2026-06-17

This doc maps the **portfolio demo** to the internal Agent Platform (`agent_elixir`, `orchestrator_elixir`, `phoenix_server_elixir`) so future work stays aligned without copying proprietary details.

Internal reference docs (same monorepo):

- `phoenix_server_elixir/docs/ai-developer-pipeline-plan.md`
- `phoenix_server_elixir/docs/orchestrator-consolidation-and-ops-dashboard-plan.md`
- `phoenix_server_elixir/docs/harness-engineering-alignment.md`
- `phoenix_server_elixir/docs/orchestrator-runtime-architecture-mermaid.md`
- `agent_elixir/recipes/AGENTIC_POLICY_RECIPES.md`

---

## High-level mapping

| Internal | Portfolio demo |
|----------|----------------|
| `orchestrator_elixir` (control plane) | FastAPI + LangGraph |
| `agent_elixir` (skills/tools) | Python tools module |
| `phoenix_server_elixir` (product UI) | React run + trace UI |
| Oban job queues | In-process async run + optional DB events |
| `DeveloperWorker` stages | LangGraph nodes |
| `ManagerWorker` (plan) | **Planner** node |
| Cursor CLI / agent HTTP (execute) | **Generator** node + tools |
| `validating` stage | **Evaluator** node |
| Ops dashboard (`GET /dashboard`) | Trace panel (checklist, artifacts, log) |
| `PipelineChatLive` (product trigger) | Run panel (prompt → trigger) |

---

## Stage mapping

### Internal developer stages

From `orchestrator_elixir/lib/orchestrator_elixir/ops_job_detail.ex`:

```
starting → preflight → preparing → executing → validating → completed | failed
```

### Portfolio stages

```
preflight → planner → generator → evaluator → report
```

| Internal stage | Portfolio equivalent |
|----------------|---------------------|
| `starting` | Run created, workspace path assigned |
| `preflight` | **Preflight** node (request, recipe, policy schema, manifest) |
| `preparing` | Policy feedforward + read sprint contract before Generator |
| `executing` | **Planner** + **Generator** (LLM work) |
| `validating` | **Evaluator** node (deterministic) |
| `completed` / `failed` | Final provenance + Report |

---

## Preflight mapping

### Internal (`run_stage1_preflight`)

- Bundle validation (`index.md`, `manifest.json`)
- Screenshot folder validation per ticket keys
- Write `run_manifest.json` (planned tickets)
- Write `.ai/provenance.json` (run_id, bundle_hash, rule files)

### Portfolio (public-safe)

- Request + recipe validation
- Policy YAML schema validation
- Write `run_manifest.json` (recipe_id, policy_ids, request hash)
- Write draft `.ai/provenance.json`

**Excluded:** Jira bundles, screenshot folders, epic keys, hydration.

---

## Policy mapping

### Internal

- `agent_elixir/policies/policy_schema_v1.yaml`
- `developer_pipeline_policy_v1.yaml`, `web_ui_policy_v1.yaml`, etc.
- Loaded via `OrchestratorElixir.PolicyLoader` → Python `policy_apply`
- Feedforward: injected into task text (`apply_autonomy_policy/2`)
- Evidence: required artifacts in policy YAML

### Portfolio

- Simplified `policy_schema_v1.yaml`
- `architecture_policy_v1.yaml`, `code_quality_policy_v1.yaml`
- Load in Preflight; feedforward to Generator prompt
- Evaluator enforces `evidence_policy` + `verification.commands`

---

## Skills / tools mapping

| Internal skill | Portfolio tool |
|----------------|----------------|
| `env_preflight` | Preflight node env checks |
| `policy_apply` / `policy_validate` | `policy_check` tool |
| `file_read` / `write_file` | `file_read` / `file_write` |
| `run_lint` / `run_tests` | `run_ruff` / `run_pytest` |
| `ticket_to_test_plan` | Part of Planner output (test intent in sprint contract) |
| `test_build_or_update` | Generator writes tests |
| `verify_and_report` | Evaluator writes `validation_report.json` |
| `workspace_hydrate` | Skip (no Jira bundle); optional scaffold copy |
| `jira_*`, `git_*` | **Excluded** |

---

## Provenance mapping

### Internal

- File: `.ai/provenance.json` at preflight (bundle_hash, rule_files, project_profile)
- Protocol: `apply_provenance_protocol/3` — commit trailers in Cursor task
- Screenshot: `.ai/screenshot_usage_summary.json`

### Portfolio

- File: `.ai/provenance.json` — run_id, recipe, policies, agent output validity, postflight verdict
- No git commit trailers
- No screenshot usage summary

---

## UI mapping

### Internal ops dashboard (`dashboard_html.ex`)

- Poll `/status` every 4s
- Job detail `/ops/jobs/:id` every 2s
- **Stage checklist** (done / active / pending / failed)
- **Artifacts** present/missing scan
- **Related jobs** (manager ↔ developer)
- **Log tail** with scroll preservation
- Cancel actions, queue summary, completion history

### Portfolio trace UI

Keep for v1:

- Stage checklist
- Artifacts present/missing
- Event timeline
- Provenance JSON viewer
- Final files + verdict

Defer:

- Queue management, cancel stale, multi-job history
- Manager/developer job linkage (single run pipeline)

---

## What NOT to port

| Internal feature | Reason |
|------------------|--------|
| Jira epic bundle export | Proprietary workflow + credentials |
| Screenshot evidence gates | Domain-specific (Momentum/GTIN) |
| Cursor CLI / Azure Codex executors | Internal executor plumbing |
| Git clone/push/commit protocols | Out of scope for lite demo |
| Oban uniqueness, retry storms | Enterprise job infra |
| GTIN provenance commit trailers | Internal delivery tracking |
| Phoenix LiveView product UI | Different stack; patterns only |

---

## Anthropic alignment (internal doc reference)

From `harness-engineering-alignment.md`:

| Anthropic concept | Internal today | Portfolio demo |
|-------------------|----------------|----------------|
| Planner | ManagerWorker | Planner node |
| Generator | DeveloperWorker + Cursor | Generator node |
| Evaluator | `validating` stage (mostly computational) | Evaluator node |
| File handoffs | `artifacts/*`, `.ai/*` | `handoffs/*`, `artifacts/*` |
| Sprint contracts | Partial (Stage 2 protocol) | `sprint_contract.json` |
| Multi-hour loops | Not built | **Excluded** (single sprint) |

---

## Interview one-liner

> I built production multi-agent delivery systems with strict artifact contracts and observability; this public repo is a focused FastAPI/LangGraph reference implementation of those harness patterns — preflight, policy gates, file handoffs, deterministic evaluation, and provenance — without proprietary integrations.
