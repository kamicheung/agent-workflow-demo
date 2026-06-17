from typing import Any

from app.config import get_settings
from app.graph.state import HarnessState
from app.policies.loader import load_recipe, load_recipe_policies, validate_policy_schema
from app.tracing.events import make_event, utc_now_iso
from app.workspace.manager import WorkspaceManager


def preflight_node(state: HarnessState) -> dict[str, Any]:
    run_id = state["run_id"]
    user_request = state["user_request"]
    events: list[dict] = [make_event("preflight_started", run_id, "preflight")]

    if len(user_request.strip()) < 10:
        events.append(
            make_event(
                "preflight_check",
                run_id,
                "preflight",
                {"id": "request_schema", "status": "failed", "detail": "Request too short"},
            )
        )
        return {
            "status": "failed",
            "current_node": "preflight",
            "error": "Request too short",
            "events": events,
        }

    events.append(
        make_event(
            "preflight_check",
            run_id,
            "preflight",
            {"id": "request_schema", "status": "passed"},
        )
    )

    try:
        recipe = load_recipe(state.get("recipe_id", "fastapi_feature_v1"))
        events.append(
            make_event(
                "preflight_check",
                run_id,
                "preflight",
                {"id": "recipe_resolved", "status": "passed", "recipe_id": recipe["id"]},
            )
        )
        for policy in load_recipe_policies(recipe):
            errors = validate_policy_schema(policy)
            if errors:
                raise ValueError(f"Policy invalid: {errors}")
        policy_ids = recipe.get("policies", [])
        events.append(
            make_event(
                "preflight_check",
                run_id,
                "preflight",
                {
                    "id": "policy_schema_valid",
                    "status": "passed",
                    "policy_ids": policy_ids,
                },
            )
        )
    except Exception as exc:
        events.append(
            make_event(
                "preflight_check",
                run_id,
                "preflight",
                {"id": "recipe_or_policy", "status": "failed", "detail": str(exc)},
            )
        )
        return {
            "status": "failed",
            "current_node": "preflight",
            "error": str(exc),
            "events": events,
        }

    ws = WorkspaceManager(run_id)
    ws.create()
    ws.seed_scaffold(get_settings().templates_dir)

    manifest = {
        "run_id": run_id,
        "recipe_id": recipe["id"],
        "policy_ids": recipe.get("policies", []),
        "user_request_preview": user_request[:120],
        "user_request_hash": WorkspaceManager.hash_text(user_request),
        "workspace_path": str(ws.root),
        "started_at": utc_now_iso(),
        "preflight_checks": [
            {"id": "request_schema", "status": "passed"},
            {"id": "recipe_resolved", "status": "passed"},
            {"id": "policy_schema_valid", "status": "passed"},
        ],
    }
    ws.write_json("run_manifest.json", manifest)

    provenance_draft = {
        "run_id": run_id,
        "recipe_id": recipe["id"],
        "policy_versions": {pid: "1.0.0" for pid in recipe.get("policies", [])},
        "started_at": manifest["started_at"],
        "verdict": "pending",
    }
    ws.write_json(".ai/provenance.json", provenance_draft)

    events.append(make_event("node_completed", run_id, "preflight", {"workspace_path": str(ws.root)}))

    return {
        "workspace_path": str(ws.root),
        "recipe_id": recipe["id"],
        "current_node": "preflight",
        "retry_count": state.get("retry_count", 0),
        "events": events,
    }
