import time

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health():
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_create_run_and_poll():
    request = (
        "Build a FastAPI endpoint that accepts customer feedback and stores it in Postgres."
    )
    res = client.post("/api/runs", json={"request": request})
    assert res.status_code == 200
    run_id = res.json()["run_id"]

    final = None
    for _ in range(60):
        detail = client.get(f"/api/runs/{run_id}")
        assert detail.status_code == 200
        body = detail.json()
        if body["status"] in ("completed", "failed"):
            final = body
            break
        time.sleep(0.25)

    assert final is not None
    assert final["verdict"] == "passed"
    assert final["stage_checklist"]
    assert any(a["present"] for a in final["artifacts"])

    trace = client.get(f"/api/runs/{run_id}/trace")
    assert trace.status_code == 200
    assert len(trace.json()["events"]) > 3

    stages = client.get(f"/api/runs/{run_id}/stages")
    assert stages.status_code == 200
    body = stages.json()
    assert len(body["stages"]) == 5
    assert body["stages"][0]["id"] == "preflight"
    assert any(s["id"] == "planner" for s in body["stages"])
