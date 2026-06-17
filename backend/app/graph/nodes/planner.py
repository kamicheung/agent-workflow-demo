from typing import Any

from app.agents.schemas import SpecOutput, SprintContract
from app.graph.state import HarnessState
from app.llm.client import PlannerLLM
from app.tracing.events import make_event
from app.workspace.manager import WorkspaceManager


def planner_node(state: HarnessState) -> dict[str, Any]:
    run_id = state["run_id"]
    events: list[dict] = [make_event("node_started", run_id, "planner")]

    planner = PlannerLLM()
    spec, contract, prompt = planner.plan(state["user_request"])

    ws = WorkspaceManager(run_id)
    ws.write_json("handoffs/spec.json", spec.model_dump())
    ws.write_json("handoffs/sprint_contract.json", contract.model_dump())
    ws.write_text("handoffs/planner_prompt.txt", prompt)

    events.append(
        make_event(
            "structured_output",
            run_id,
            "planner",
            {"schema": "SpecOutput", "valid": True},
        )
    )
    events.append(make_event("node_completed", run_id, "planner"))

    return {
        "spec": spec.model_dump(),
        "sprint_contract": contract.model_dump(),
        "current_node": "planner",
        "events": events,
    }
