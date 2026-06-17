# Decisions and Rationale

Last updated: 2026-06-17

Record of architectural decisions for this portfolio project. Use when revisiting design or when chat context is lost.

---

## D1: Harness model, not five equal LLM agents

**Decision:** Use Preflight → Planner → Generator → Evaluator → Report (2 LLM steps).

**Rejected:** Planner / Architect / Developer / Validator Agent / Reporter as five peer LLM nodes.

**Rationale:**

- Internal production system validates with **deterministic** postflight, not LLM self-approval
- Five chat agents look like LangGraph tutorials (Tier 2)
- Harness + gates demonstrate Tier 3 (reliability)
- Real platform: Manager plans, Developer executes, `validating` stage is computational

---

## D2: Evaluator is deterministic

**Decision:** Evaluator node runs schema checks, policy rules, ruff, pytest. It owns pass/fail.

**Rejected:** LLM "Validator Agent" as the only quality gate.

**Rationale:**

- Matches `DeveloperWorker` `validating` stage
- "Model grades its own homework" fails credibility with senior reviewers
- Optional **Review** LLM may advise or suggest retry — never override failed pytest/ruff

---

## D3: Keep Planner (one LLM planning step)

**Decision:** Include Planner that writes `spec.json` + `sprint_contract.json`.

**Rejected:** Single-shot prompt → codegen with no planning handoff.

**Rationale:**

- Maps to ManagerWorker + file handoffs (Anthropic / internal direction)
- Gives Evaluator a contract to enforce
- Cheap structured call; high portfolio signal

**Rejected:** Separate Architect node — folded into Planner.

---

## D4: One bounded retry

**Decision:** Evaluator fail → Generator (max 1 retry) → Evaluator again.

**Rationale:**

- Shows feedback loops without agent spaghetti
- Matches harness engineering "steering loop" concept
- Bounded for predictable demos and cost

---

## D5: File-based handoffs

**Decision:** Stages read/write JSON under `handoffs/` and `artifacts/`.

**Rejected:** Unlimited chat history passed between agents.

**Rationale:**

- Anthropic harness pattern
- Internal direction: artifacts as contract between steps
- Easier to debug, trace, and screenshot for portfolio

---

## D6: Trace UI = ops checklist, not agent chat graph

**Decision:** Primary observability UI mirrors internal ops job detail (checklist, artifacts, timeline).

**Rejected:** Full LangSmith clone; agent-to-agent message bubbles as main view.

**Rationale:**

- Internal ops dashboard is the proven pattern for engineer trust
- Workflow strip is supplementary visual
- Recruiters need verdict + artifacts quickly

---

## D7: Public-safe domain only

**Decision:** Demo domain = FastAPI feature from NL request (feedback API).

**Rejected:** Jira bundles, Momentum, git push, Cursor CLI, GTIN flows.

**Rationale:**

- Showcase patterns without proprietary logic
- Runnable without company credentials

---

## D8: Stack = FastAPI + LangGraph + React

**Decision:** Python backend, LangGraph orchestration, Next.js + TypeScript frontend.

**Rejected:** Port Elixir/Oban/Phoenix stack to public repo. Vite-only SPA (migrated to Next.js for consistency with other monorepo apps).

**Rationale:**

- Portfolio asks for FastAPI / modern AI stack explicitly
- Internal patterns transfer; implementation doesn't need to match language
- Broader hiring manager familiarity

---

## D9: Report uses template, not LLM

**Decision:** Final Report node fills template from state + provenance.

**Rejected:** Fifth LLM call for summary.

**Rationale:**

- Report adds no trust signal
- Template is honest and fast
- LLM budget spent on Planner + Generator only

---

## D10: Anthropic naming as vocabulary, not headline

**Decision:** Use Planner / Generator / Evaluator labels; cite Anthropic as inspiration in README.

**Rejected:** Brand repo as "Anthropic clone" or multi-hour autonomous factory.

**Rationale:**

- Accurate: simplified single-sprint version
- Primary story is **production harness**, not blog post cosplay

---

## D11: Include provenance + preflight explicitly

**Decision:** First-class `run_manifest.json`, `.ai/provenance.json`, preflight checks in UI.

**Rationale:**

- Core differentiator from toy agent demos
- Maps directly to internal platform
- User (Kami) explicitly requested this after initial 5-agent plan

---

## D12: Lite persistence

**Decision:** In-memory or SQLite acceptable for v1; Postgres optional in Docker.

**Rejected:** Full Oban-style job queue, completion history DB, cancel APIs.

**Rationale:**

- Nobody hiring for AI Engineer needs Oban in a portfolio demo
- Trace events + optional DB sufficient

---

## Open questions (resolve at implementation)

| Question | Default if unset |
|----------|------------------|
| Repo lives inside monorepo vs separate GitHub repo | Separate public repo when published |
| Review LLM in v1? | Skip; add in Phase 6 |
| Playwright in Evaluator? | Skip v1; pytest only |
| Postgres vs SQLite? | SQLite for simplicity |

---

## Key README sentences

Use in final README:

> This demo intentionally uses fewer LLM steps and more deterministic gates, because production agent systems should minimize unverifiable model calls and rely on policy, tests, and traceable artifacts for trust.

> Multi-stage **Planner → Generator → Evaluator** harness with policy gates, file-based handoffs, and provenance — inspired by production agent delivery patterns and simplified Anthropic-style sprint contracts.

---

## Conversation lineage

Design synthesized from:

- Internal Agent Platform analysis (`agent_elixir`, `orchestrator_elixir`, `phoenix_server_elixir`)
- Planning thread June 2026 (Cursor + ChatGPT alignment)
- Internal docs: `harness-engineering-alignment.md`, consolidation plan, pipeline plan

This `docs/` folder is the **source of truth** if chat history is unavailable.
