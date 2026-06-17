from pathlib import Path
from typing import Any

from app.agents.schemas import CheckResult, SprintContract, ValidationReport
from app.config import get_settings
from app.graph.state import HarnessState
from app.policies.loader import load_recipe, load_recipe_policies, policy_check_files
from app.tools.filesystem import run_pytest, run_ruff
from app.tracing.events import make_event, utc_now_iso
from app.workspace.manager import WorkspaceManager


def evaluator_node(state: HarnessState) -> dict[str, Any]:
    run_id = state["run_id"]
    workspace = Path(state["workspace_path"])
    events: list[dict] = [make_event("node_started", run_id, "evaluator")]

    contract = SprintContract.model_validate(state["sprint_contract"])
    checks: list[CheckResult] = []

    missing = [f for f in contract.must_have.files if not (workspace / f).is_file()]
    checks.append(
        CheckResult(
            id="artifact_completeness",
            status="passed" if not missing else "failed",
            detail=None if not missing else f"Missing: {', '.join(missing)}",
        )
    )

    if not missing:
        recipe = load_recipe(state.get("recipe_id", "fastapi_feature_v1"))
        policies = load_recipe_policies(recipe)
        for raw in policy_check_files(workspace, policies):
            checks.append(CheckResult(**raw))

        if all(c.status != "failed" for c in checks):
            ruff = run_ruff(workspace)
            checks.append(
                CheckResult(
                    id="ruff",
                    status="passed" if ruff["ok"] else "failed",
                    exit_code=ruff.get("exit_code"),
                    detail=ruff.get("stderr") or ruff.get("stdout"),
                )
            )

        if all(c.status != "failed" for c in checks):
            pytest = run_pytest(workspace)
            checks.append(
                CheckResult(
                    id="pytest",
                    status="passed" if pytest["ok"] else "failed",
                    exit_code=pytest.get("exit_code"),
                    detail=pytest.get("stderr") or pytest.get("stdout"),
                )
            )

    verdict = "passed" if all(c.status == "passed" for c in checks) else "failed"
    retry_recommended = verdict == "failed" and state.get("retry_count", 0) < get_settings().max_retries

    report = ValidationReport(
        verdict=verdict,
        checks=checks,
        retry_recommended=retry_recommended,
        evaluated_at=utc_now_iso(),
    )

    ws = WorkspaceManager(run_id, workspace)
    ws.write_json("artifacts/validation_report.json", report.model_dump())

    events.append(
        make_event(
            "evaluator_verdict",
            run_id,
            "evaluator",
            {"verdict": verdict, "retry_recommended": retry_recommended},
        )
    )
    events.append(
        make_event("policy_result", run_id, "evaluator", {"checks": [c.model_dump() for c in checks]})
    )
    events.append(make_event("node_completed", run_id, "evaluator"))

    return {
        "validation_report": report.model_dump(),
        "verdict": verdict,
        "current_node": "evaluator",
        "events": events,
    }


def route_after_evaluator(state: HarnessState) -> str:
    report = state.get("validation_report") or {}
    if report.get("verdict") == "passed":
        return "report"
    if report.get("retry_recommended"):
        return "retry"
    return "report"
