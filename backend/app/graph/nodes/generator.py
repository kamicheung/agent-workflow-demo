from typing import Any

from app.agents.schemas import SpecOutput, SprintContract
from app.graph.state import HarnessState
from app.llm.client import GeneratorLLM
from app.tools.filesystem import file_write
from app.tracing.events import make_event
from pathlib import Path


def generator_node(state: HarnessState) -> dict[str, Any]:
    run_id = state["run_id"]
    workspace = Path(state["workspace_path"])
    events: list[dict] = [make_event("node_started", run_id, "generator")]

    spec = SpecOutput.model_validate(state["spec"])
    contract = SprintContract.model_validate(state["sprint_contract"])
    include_tests = state.get("include_tests", True)

    generator = GeneratorLLM(include_tests=include_tests)
    files, prompt = generator.generate(state["user_request"], spec, contract)

    written: list[str] = []
    for rel, content in files.items():
        file_write(workspace, rel, content)
        events.append(
            make_event("tool_invoked", run_id, "generator", {"tool": "file_write", "path": rel})
        )
        written.append(rel)

    ws_notes = {"files_changed": written, "retry_count": state.get("retry_count", 0)}
    notes_path = workspace / "handoffs" / "generator_notes.json"
    notes_path.parent.mkdir(parents=True, exist_ok=True)
    import json

    notes_path.write_text(json.dumps(ws_notes, indent=2), encoding="utf-8")
    (workspace / "handoffs" / "generator_prompt.txt").write_text(prompt, encoding="utf-8")

    events.append(make_event("node_completed", run_id, "generator", {"files": written}))

    return {
        "generated_files": written,
        "current_node": "generator",
        "events": events,
    }
