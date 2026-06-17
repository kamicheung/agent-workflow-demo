from collections.abc import Callable
from typing import Any

from langgraph.graph import END, StateGraph

from app.graph.nodes.evaluator import evaluator_node, route_after_evaluator
from app.graph.nodes.generator import generator_node
from app.graph.nodes.planner import planner_node
from app.graph.nodes.preflight import preflight_node
from app.graph.nodes.report import report_node
from app.graph.state import HarnessState
from app.tracing.events import make_event


def _route_after_preflight(state: HarnessState) -> str:
    if state.get("status") == "failed":
        return "end"
    return "planner"


def retry_node(state: HarnessState) -> dict[str, Any]:
    run_id = state["run_id"]
    new_count = state.get("retry_count", 0) + 1
    events = [
        make_event(
            "retry_scheduled",
            run_id,
            "evaluator",
            {"retry_count": new_count, "target": "generator"},
        )
    ]
    return {"retry_count": new_count, "include_tests": True, "events": events}


def build_graph():
    graph = StateGraph(HarnessState)

    graph.add_node("preflight", preflight_node)
    graph.add_node("planner", planner_node)
    graph.add_node("generator", generator_node)
    graph.add_node("evaluator", evaluator_node)
    graph.add_node("retry", retry_node)
    graph.add_node("report", report_node)

    graph.set_entry_point("preflight")

    graph.add_conditional_edges(
        "preflight",
        _route_after_preflight,
        {"planner": "planner", "end": END},
    )
    graph.add_edge("planner", "generator")
    graph.add_edge("generator", "evaluator")
    graph.add_conditional_edges(
        "evaluator",
        route_after_evaluator,
        {"report": "report", "retry": "retry"},
    )
    graph.add_edge("retry", "generator")
    graph.add_edge("report", END)

    return graph.compile()


def run_harness(
    run_id: str,
    user_request: str,
    *,
    include_tests: bool = True,
    recipe_id: str = "fastapi_feature_v1",
    on_partial: Callable[[dict], None] | None = None,
) -> HarnessState:
    app = build_graph()
    initial: HarnessState = {
        "run_id": run_id,
        "user_request": user_request,
        "recipe_id": recipe_id,
        "status": "running",
        "current_node": "preflight",
        "retry_count": 0,
        "include_tests": include_tests,
        "events": [make_event("run_started", run_id, "preflight", {"request_preview": user_request[:80]})],
    }
    final: HarnessState = dict(initial)
    if on_partial:
        on_partial(dict(final))

    for step in app.stream(initial, stream_mode="updates"):
        for _node, update in step.items():
            if not isinstance(update, dict):
                continue
            for key, value in update.items():
                if key == "events" and isinstance(value, list):
                    final.setdefault("events", [])
                    if isinstance(final["events"], list):
                        final["events"] = list(final["events"]) + value
                    else:
                        final["events"] = value
                else:
                    final[key] = value
            if on_partial:
                on_partial(dict(final))
    return final  # type: ignore[return-value]
