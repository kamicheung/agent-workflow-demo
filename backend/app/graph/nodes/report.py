from typing import Any

from app.graph.state import HarnessState, STAGES
from app.tracing.events import make_event, utc_now_iso
from app.workspace.manager import WorkspaceManager


def report_node(state: HarnessState) -> dict[str, Any]:
    run_id = state["run_id"]
    events: list[dict] = [make_event("node_started", run_id, "report")]

    verdict = state.get("verdict", "failed")
    status = "completed" if verdict == "passed" else "failed"
    validation = state.get("validation_report") or {}
    files = state.get("generated_files") or []

    summary_lines = [
        f"Run {run_id} finished with verdict: {verdict}.",
        f"Generated files: {', '.join(files) if files else 'none'}.",
    ]
    if validation.get("checks"):
        failed = [c["id"] for c in validation["checks"] if c.get("status") == "failed"]
        if failed:
            summary_lines.append(f"Failed checks: {', '.join(failed)}.")

    report_summary = " ".join(summary_lines)

    ws = WorkspaceManager(run_id)
    prov = ws.read_json(".ai/provenance.json") or {}
    prov.update(
        {
            "handoffs": {
                "spec": "handoffs/spec.json",
                "sprint_contract": "handoffs/sprint_contract.json",
            },
            "agent_outputs": {
                "planner": {"schema": "SpecOutput", "valid": bool(state.get("spec"))},
                "generator": {"schema": "GeneratorOutput", "valid": bool(files)},
            },
            "files_generated": files,
            "postflight": {
                "validation_report": validation,
            },
            "retry_count": state.get("retry_count", 0),
            "verdict": verdict,
            "finished_at": utc_now_iso(),
        }
    )
    ws.write_json(".ai/provenance.json", prov)

    events.append(make_event("run_completed", run_id, "report", {"verdict": verdict, "status": status}))

    return {
        "status": status,
        "current_node": "report",
        "report_summary": report_summary,
        "events": events,
    }


def build_stage_checklist(current_node: str, status: str, verdict: str | None = None) -> list[dict]:
    checklist = []
    current_idx = STAGES.index(current_node) if current_node in STAGES else -1
    terminal_failed = status == "failed" or verdict == "failed"

    for idx, name in enumerate(STAGES):
        if status == "completed" and verdict == "passed":
            st = "done"
        elif terminal_failed and idx < current_idx:
            st = "done"
        elif terminal_failed and idx == current_idx:
            st = "failed"
        elif idx < current_idx:
            st = "done"
        elif idx == current_idx and status == "running":
            st = "active"
        else:
            st = "pending"
        checklist.append({"name": name, "status": st})
    return checklist
