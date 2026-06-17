import asyncio
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from uuid import uuid4

from app.graph.builder import run_harness
from app.graph.nodes.report import build_stage_checklist
from app.policies.loader import load_recipe


@dataclass
class RunRecord:
    run_id: str
    user_request: str
    status: str = "pending"
    current_node: str = "preflight"
    verdict: str | None = None
    workspace_path: str | None = None
    report_summary: str | None = None
    error: str | None = None
    events: list[dict[str, Any]] = field(default_factory=list)
    result: dict[str, Any] | None = None


class RunStore:
    def __init__(self) -> None:
        self._runs: dict[str, RunRecord] = {}
        self._lock = threading.Lock()
        self._subscribers: dict[str, list[asyncio.Queue]] = {}

    def create_run(self, user_request: str, include_tests: bool = True) -> RunRecord:
        run_id = str(uuid4())
        record = RunRecord(run_id=run_id, user_request=user_request, status="running")
        with self._lock:
            self._runs[run_id] = record
        thread = threading.Thread(
            target=self._execute,
            args=(run_id, user_request, include_tests),
            daemon=True,
        )
        thread.start()
        return record

    def _execute(self, run_id: str, user_request: str, include_tests: bool) -> None:
        record = self._runs[run_id]

        def on_partial(state: dict) -> None:
            record.events = list(state.get("events", []))
            record.current_node = state.get("current_node", record.current_node)
            record.workspace_path = state.get("workspace_path", record.workspace_path)
            record.verdict = state.get("verdict", record.verdict)
            if state.get("status") == "failed" and state.get("error"):
                record.status = "failed"
                record.error = state.get("error")

        try:
            result = run_harness(
                run_id,
                user_request,
                include_tests=include_tests,
                on_partial=on_partial,
            )
            record.status = result.get("status", "failed")
            record.current_node = result.get("current_node", "report")
            record.verdict = result.get("verdict")
            record.workspace_path = result.get("workspace_path")
            record.report_summary = result.get("report_summary")
            record.error = result.get("error")
            record.events = result.get("events", [])
            record.result = dict(result)
        except Exception as exc:
            record.status = "failed"
            record.error = str(exc)
        self._notify(run_id)

    def get(self, run_id: str) -> RunRecord | None:
        return self._runs.get(run_id)

    def subscribe(self, run_id: str) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue()
        self._subscribers.setdefault(run_id, []).append(q)
        record = self.get(run_id)
        if record:
            for event in record.events:
                q.put_nowait(event)
        return q

    def _notify(self, run_id: str) -> None:
        record = self.get(run_id)
        if not record:
            return
        for q in self._subscribers.get(run_id, []):
            for event in record.events:
                try:
                    q.put_nowait(event)
                except asyncio.QueueFull:
                    pass

    def artifact_scan(self, run_id: str) -> list[dict]:
        record = self.get(run_id)
        if not record or not record.workspace_path:
            return []
        root = Path(record.workspace_path)
        specs = [
            ("spec", "handoffs/spec.json"),
            ("sprint_contract", "handoffs/sprint_contract.json"),
            ("validation_report", "artifacts/validation_report.json"),
            ("provenance", ".ai/provenance.json"),
            ("run_manifest", "run_manifest.json"),
        ]
        items = []
        for key, rel in specs:
            path = root / rel
            items.append(
                {
                    "key": key,
                    "relative_path": rel,
                    "present": path.is_file(),
                    "size_bytes": path.stat().st_size if path.is_file() else None,
                }
            )
        return items

    def stage_checklist(self, run_id: str) -> list[dict]:
        record = self.get(run_id)
        if not record:
            return []
        return build_stage_checklist(record.current_node, record.status, record.verdict)

    def list_recipes(self) -> list[dict]:
        recipe = load_recipe()
        return [
            {
                "id": recipe["id"],
                "name": recipe["name"],
                "nodes": recipe.get("nodes", []),
            }
        ]


run_store = RunStore()
