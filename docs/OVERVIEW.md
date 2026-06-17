# Overview

Last updated: 2026-06-17

## Purpose

Build a **public portfolio showcase** suitable for GitHub and AI Engineer job applications. Demonstrate production-minded agent engineering without exposing proprietary company architecture, business logic, or confidential implementation details.

## What hiring managers look for (tiers)

| Tier | Question | Most GitHub repos |
|------|----------|-------------------|
| **1** | Can this person build AI systems? | Sometimes |
| **2** | Can this person orchestrate agents? | Often (LangGraph tutorials) |
| **3** | Can this person make agents **reliable**? | Rarely |

This project targets **Tier 3** while still showing Tier 1–2.

## Goals

- Demonstrate agent orchestration expertise
- Demonstrate tool calling / skills / policies / recipes workflows
- Demonstrate planning and execution with **contract-driven handoffs**
- Demonstrate production-quality engineering (gates, traces, artifacts)
- Demonstrate FastAPI and modern AI architecture
- Demonstrate LangGraph (or equivalent) orchestration
- Demonstrate observability and execution tracking

## Non-goals

- Replicate proprietary company architecture
- Copy internal business logic or workflows
- Expose confidential implementation details
- Build enterprise-scale complexity (Oban, Jira, Cursor CLI, K8s, git push flows)

## Target audience

- AI Engineering hiring managers
- Applied AI hiring managers
- Technical recruiters (secondary)
- Senior software engineers evaluating harness design

## Comprehension target

A reviewer should understand the project in **under 5 minutes**:

1. README
2. Architecture diagram
3. Screenshot / sample trace
4. Run example (or recorded trace)
5. Skim code structure

## What this is

**Agentic Delivery Harness** — a lite version of patterns used in internal Agent Platform work:

```
Preflight → Planner → Generator → Evaluator → Report
     + policies + artifacts + provenance + trace UI
```

Inspired in part by **Anthropic’s Planner / Generator / Evaluator** handoff model (file-based contracts, hard evaluation thresholds), simplified to a single-sprint demo.

## What this is not

- Five equal LLM agents chatting (tutorial pattern)
- Single chatbot with one prompt
- Clone of internal Elixir/Oban/Phoenix stack
- Jira / Momentum / GTIN delivery pipeline

## Core thesis

> LLMs **generate**; deterministic systems **verify**.

Production agent systems should **minimize unverifiable model calls** and rely on **policy, tests, and traceable artifacts** for trust.

This demo intentionally uses **2 LLM steps** (Planner, Generator) plus optional advisory Review — not five peer agents.

## Success criteria (portfolio)

- [ ] Runnable via Docker or local quickstart
- [ ] Architecture diagram in docs
- [ ] UI shows stage checklist, artifacts, timeline
- [ ] Sample **passing** trace in `docs/sample-traces/`
- [ ] Sample **failing** trace (evaluator catches issue)
- [ ] README explains design in plain language
