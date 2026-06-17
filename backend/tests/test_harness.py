from app.graph.builder import run_harness


def test_preflight_fails_on_short_request():
    result = run_harness("run-short", "hi")
    assert result["status"] == "failed"
    assert result.get("error")
    types = [e["type"] for e in result["events"]]
    assert "preflight_started" in types


def test_harness_happy_path_mock():
    request = (
        "Build a FastAPI endpoint that accepts customer feedback and stores it in Postgres."
    )
    result = run_harness("run-pass", request)
    assert result["verdict"] == "passed"
    assert result["status"] == "completed"
    assert "app/main.py" in result.get("generated_files", [])
    types = [e["type"] for e in result["events"]]
    assert "evaluator_verdict" in types
    assert "run_completed" in types


def test_harness_missing_tests_fails(monkeypatch):
    monkeypatch.setenv("MOCK_LLM", "true")
    from app.config import get_settings

    get_settings.cache_clear()
    settings = get_settings()
    monkeypatch.setattr(settings, "max_retries", 0)

    request = (
        "Build a FastAPI endpoint that accepts customer feedback and stores it in Postgres."
    )
    result = run_harness("run-fail", request, include_tests=False)
    assert result["verdict"] == "failed"
    assert result["status"] == "failed"
    report = result.get("validation_report") or {}
    failed = [c for c in report.get("checks", []) if c["status"] == "failed"]
    assert any(c["id"] == "artifact_completeness" for c in failed)


def test_harness_retries_then_passes():
    request = (
        "Build a FastAPI endpoint that accepts customer feedback and stores it in Postgres."
    )
    result = run_harness("run-retry", request, include_tests=False)
    assert result["verdict"] == "passed"
    assert result.get("retry_count", 0) >= 1
    assert "retry_scheduled" in [e["type"] for e in result["events"]]
