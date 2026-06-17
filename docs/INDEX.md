# Documentation Index

Source of truth for the **Agentic Delivery Harness** portfolio project.  
If chat context is lost, start here.

Last updated: 2026-06-17

---

## Quick links

| # | Document | Read when… |
|---|----------|------------|
| — | [../README.md](../README.md) | Entry point |
| 1 | [OVERVIEW.md](OVERVIEW.md) | Goals, audience, tier framing |
| 2 | [ARCHITECTURE.md](ARCHITECTURE.md) | Stack, graph, API, state |
| 3 | [HARNESS-MODEL.md](HARNESS-MODEL.md) | Preflight → Planner → Generator → Evaluator → Report |
| 4 | [INTERNAL-PLATFORM-MAPPING.md](INTERNAL-PLATFORM-MAPPING.md) | Mapping to real Agent Platform |
| 5 | [ARTIFACTS-AND-PROVENANCE.md](ARTIFACTS-AND-PROVENANCE.md) | File contracts, policies, JSON schemas |
| 6 | [UI-AND-TRACE.md](UI-AND-TRACE.md) | React UI, checklist, timeline |
| 7 | [IMPLEMENTATION-PLAN.md](IMPLEMENTATION-PLAN.md) | Phased build checklist |
| 8 | [DECISIONS.md](DECISIONS.md) | Why we chose this shape |
| 9 | [sample-traces/README.md](sample-traces/README.md) | Recorded runs (placeholder) |

---

## 30-second recap

**Build:** Lite public demo of production agent harness patterns.

**Pipeline:**
```
Preflight → Planner → Generator → Evaluator → Report
```

**LLM steps:** 2 (Planner, Generator). **Trust:** deterministic Evaluator + policies + artifacts.

**Not building:** Jira, git, Oban, Cursor, five equal chat agents.

**Stack:** FastAPI, LangGraph, OpenAI, React.

---

## Related internal docs (same monorepo)

```
phoenix_server_elixir/docs/ai-developer-pipeline-plan.md
phoenix_server_elixir/docs/orchestrator-consolidation-and-ops-dashboard-plan.md
phoenix_server_elixir/docs/harness-engineering-alignment.md
agent_elixir/recipes/AGENTIC_POLICY_RECIPES.md
```

---

**Status:** Implemented (v0.1)

## Next step

Run locally — see [README.md](../README.md). Tests: `cd backend && pytest -v`.
