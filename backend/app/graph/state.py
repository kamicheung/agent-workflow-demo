import operator
from typing import Annotated, Any, Literal, TypedDict

from app.agents.schemas import SpecOutput, SprintContract, ValidationReport


class HarnessState(TypedDict, total=False):
    run_id: str
    user_request: str
    recipe_id: str
    status: Literal["pending", "running", "completed", "failed"]
    current_node: str
    retry_count: int
    workspace_path: str
    error: str | None
    spec: dict[str, Any]
    sprint_contract: dict[str, Any]
    generated_files: list[str]
    validation_report: dict[str, Any]
    report_summary: str
    verdict: str
    events: Annotated[list[dict[str, Any]], operator.add]
    include_tests: bool


STAGES = ["preflight", "planner", "generator", "evaluator", "report"]
