import json
from pathlib import Path
from typing import Any

from app.graph.state import STAGES
from app.graph.nodes.report import build_stage_checklist
from app.policies.loader import load_recipe, load_recipe_policies
from app.store.runs import RunRecord


def _read_json(path: Path) -> dict | list | None:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def _read_text(path: Path) -> str | None:
    if not path.is_file():
        return None
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return None


def _events_for_node(events: list[dict], node: str) -> list[dict]:
    return [e for e in events if e.get("node") == node]


def _status_for_stage(stage: str, checklist: list[dict]) -> str:
    for item in checklist:
        if item["name"] == stage:
            return item["status"]
    return "pending"


def _policy_summaries(recipe: dict) -> list[dict]:
    try:
        policies = load_recipe_policies(recipe)
    except Exception:
        return []
    summaries = []
    for policy in policies:
        summaries.append(
            {
                "id": policy.get("id"),
                "name": policy.get("name"),
                "description": policy.get("description"),
                "rules": policy.get("rules", {}),
                "verification": policy.get("verification", {}),
            }
        )
    return summaries


def build_stage_details(record: RunRecord) -> dict[str, Any]:
    checklist = build_stage_checklist(record.current_node, record.status, record.verdict)
    root = Path(record.workspace_path) if record.workspace_path else None
    events = record.events or []

    manifest = _read_json(root / "run_manifest.json") if root else None
    spec = _read_json(root / "handoffs/spec.json") if root else None
    contract = _read_json(root / "handoffs/sprint_contract.json") if root else None
    validation = _read_json(root / "artifacts/validation_report.json") if root else None
    provenance = _read_json(root / ".ai/provenance.json") if root else None
    generator_notes = _read_json(root / "handoffs/generator_notes.json") if root else None
    planner_prompt = _read_text(root / "handoffs/planner_prompt.txt") if root else None
    generator_prompt = _read_text(root / "handoffs/generator_prompt.txt") if root else None
    if not planner_prompt and record.user_request:
        planner_prompt = (
            "Plan a FastAPI feature for this request. Return structured spec.\n\n"
            f"{record.user_request}"
        )
    if not generator_prompt and spec and contract:
        files = (contract.get("must_have") or {}).get("files", [])
        generator_prompt = (
            "Generate Python file contents for a FastAPI project.\n"
            f"Request: {record.user_request}\n"
            f"Spec: {json.dumps(spec)}\n"
            f"Contract files: {files}\n"
            "Return only valid Python for the listed files."
        )

    recipe = None
    try:
        recipe_id = (manifest or {}).get("recipe_id", "fastapi_feature_v1")
        recipe = load_recipe(recipe_id)
    except Exception:
        recipe = {"id": "fastapi_feature_v1", "name": "FastAPI Feature Delivery"}

    generated_files: dict[str, str] = {}
    if root and root.is_dir():
        for path in root.rglob("*"):
            if not path.is_file() or ".ai" in path.parts:
                continue
            rel = str(path.relative_to(root))
            if rel.endswith((".py", ".json", ".md", ".txt")) and not rel.startswith("handoffs/"):
                if rel.startswith(("app/", "tests/")):
                    generated_files[rel] = path.read_text(encoding="utf-8")

    stages: list[dict[str, Any]] = []

    preflight_checks = [
        e.get("payload", {})
        for e in events
        if e.get("type") == "preflight_check" and e.get("node") == "preflight"
    ]
    if not preflight_checks and manifest:
        preflight_checks = manifest.get("preflight_checks", [])

    stages.append(
        {
            "id": "preflight",
            "label": "Preflight",
            "status": _status_for_stage("preflight", checklist),
            "summary": "Validate request, resolve recipe, load policies, create workspace.",
            "events": _events_for_node(events, "preflight"),
            "sections": [
                {
                    "id": "request",
                    "label": "User request",
                    "kind": "text",
                    "content": record.user_request,
                },
                {
                    "id": "checks",
                    "label": "Preflight checks",
                    "kind": "checks",
                    "content": preflight_checks,
                },
                {
                    "id": "recipe",
                    "label": "Recipe",
                    "kind": "json",
                    "content": recipe,
                },
                {
                    "id": "policies",
                    "label": "Policies loaded",
                    "kind": "json",
                    "content": _policy_summaries(recipe),
                },
                {
                    "id": "manifest",
                    "label": "Run manifest",
                    "kind": "json",
                    "content": manifest,
                },
            ],
        }
    )

    stages.append(
        {
            "id": "planner",
            "label": "Planner",
            "status": _status_for_stage("planner", checklist),
            "summary": "LLM produces structured spec and sprint contract handoffs.",
            "events": _events_for_node(events, "planner"),
            "sections": [
                {
                    "id": "prompt",
                    "label": "Planner prompt",
                    "kind": "text",
                    "content": planner_prompt,
                },
                {
                    "id": "spec",
                    "label": "spec.json",
                    "kind": "json",
                    "content": spec,
                },
                {
                    "id": "contract",
                    "label": "sprint_contract.json",
                    "kind": "json",
                    "content": contract,
                },
            ],
        }
    )

    stages.append(
        {
            "id": "generator",
            "label": "Generator",
            "status": _status_for_stage("generator", checklist),
            "summary": "LLM + file_write tools emit code into the run workspace.",
            "events": _events_for_node(events, "generator"),
            "sections": [
                {
                    "id": "prompt",
                    "label": "Generator prompt",
                    "kind": "text",
                    "content": generator_prompt,
                },
                {
                    "id": "notes",
                    "label": "Generator notes",
                    "kind": "json",
                    "content": generator_notes,
                },
                {
                    "id": "files",
                    "label": "Generated files",
                    "kind": "files",
                    "content": generated_files,
                },
            ],
        }
    )

    eval_checks = []
    if validation and isinstance(validation, dict):
        eval_checks = validation.get("checks", [])
    elif any(e.get("type") == "policy_result" for e in events):
        for e in events:
            if e.get("type") == "policy_result":
                eval_checks = e.get("payload", {}).get("checks", [])

    stages.append(
        {
            "id": "evaluator",
            "label": "Evaluator",
            "status": _status_for_stage("evaluator", checklist),
            "summary": "Deterministic gates: artifacts, policy rules, ruff, pytest.",
            "events": _events_for_node(events, "evaluator"),
            "sections": [
                {
                    "id": "checks",
                    "label": "Validation checks",
                    "kind": "checks",
                    "content": eval_checks,
                },
                {
                    "id": "report",
                    "label": "validation_report.json",
                    "kind": "json",
                    "content": validation,
                },
            ],
        }
    )

    stages.append(
        {
            "id": "report",
            "label": "Report",
            "status": _status_for_stage("report", checklist),
            "summary": "Finalize provenance and run summary.",
            "events": _events_for_node(events, "report"),
            "sections": [
                {
                    "id": "summary",
                    "label": "Report summary",
                    "kind": "text",
                    "content": record.report_summary,
                },
                {
                    "id": "provenance",
                    "label": "Provenance",
                    "kind": "json",
                    "content": provenance,
                },
            ],
        }
    )

    return {
        "run_id": record.run_id,
        "status": record.status,
        "current_node": record.current_node,
        "verdict": record.verdict,
        "stage_order": list(STAGES),
        "stages": stages,
    }
