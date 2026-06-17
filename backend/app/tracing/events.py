from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def make_event(
    event_type: str,
    run_id: str,
    node: str,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "id": str(uuid4()),
        "type": event_type,
        "run_id": run_id,
        "node": node,
        "timestamp": utc_now_iso(),
        "payload": payload or {},
    }
