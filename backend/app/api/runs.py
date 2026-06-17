import json
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from sse_starlette.sse import EventSourceResponse

from app.agents.schemas import RunRequest
from app.api.stage_detail import build_stage_details
from app.config import get_settings
from app.store.runs import run_store

router = APIRouter(prefix="/api", tags=["runs"])


@router.get("/health")
def health():
    return {"status": "ok", "mock_llm": get_settings().mock_llm}


@router.get("/recipes")
def list_recipes():
    return {"recipes": run_store.list_recipes()}


@router.post("/runs")
def create_run(body: RunRequest):
    get_settings()
    record = run_store.create_run(body.request)
    return {
        "run_id": record.run_id,
        "status": record.status,
    }


@router.get("/runs/{run_id}")
def get_run(run_id: str):
    record = run_store.get(run_id)
    if not record:
        raise HTTPException(status_code=404, detail="Run not found")
    return {
        "run_id": record.run_id,
        "status": record.status,
        "current_node": record.current_node,
        "verdict": record.verdict,
        "workspace_path": record.workspace_path,
        "report_summary": record.report_summary,
        "error": record.error,
        "stage_checklist": run_store.stage_checklist(run_id),
        "artifacts": run_store.artifact_scan(run_id),
    }


@router.get("/runs/{run_id}/stages")
def get_stages(run_id: str):
    record = run_store.get(run_id)
    if not record:
        raise HTTPException(status_code=404, detail="Run not found")
    return build_stage_details(record)


@router.get("/runs/{run_id}/trace")
def get_trace(run_id: str):
    record = run_store.get(run_id)
    if not record:
        raise HTTPException(status_code=404, detail="Run not found")
    return {"run_id": run_id, "events": record.events}


@router.get("/runs/{run_id}/provenance")
def get_provenance(run_id: str):
    record = run_store.get(run_id)
    if not record or not record.workspace_path:
        raise HTTPException(status_code=404, detail="Provenance not found")
    path = Path(record.workspace_path) / ".ai" / "provenance.json"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Provenance not found")
    return json.loads(path.read_text(encoding="utf-8"))


@router.get("/runs/{run_id}/artifacts")
def get_artifacts(run_id: str):
    record = run_store.get(run_id)
    if not record or not record.workspace_path:
        raise HTTPException(status_code=404, detail="Run not found")
    root = Path(record.workspace_path)
    files = {}
    for path in root.rglob("*"):
        if path.is_file() and ".ai" not in path.parts:
            rel = str(path.relative_to(root))
            if rel.endswith((".py", ".json", ".md")):
                files[rel] = path.read_text(encoding="utf-8")
    return {
        "run_id": run_id,
        "verdict": record.verdict,
        "report_summary": record.report_summary,
        "artifacts": run_store.artifact_scan(run_id),
        "files": files,
    }


@router.get("/runs/{run_id}/stream")
async def stream_run(run_id: str):
    record = run_store.get(run_id)
    if not record:
        raise HTTPException(status_code=404, detail="Run not found")

    async def event_generator():
        import asyncio

        seen = 0
        while True:
            current = run_store.get(run_id)
            if not current:
                break
            while seen < len(current.events):
                yield {"event": "trace", "data": json.dumps(current.events[seen])}
                seen += 1
            if current.status in ("completed", "failed"):
                break
            await asyncio.sleep(0.5)

    return EventSourceResponse(event_generator())
