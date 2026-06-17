# Sample Traces

Recorded execution event streams from mock LLM runs (`MOCK_LLM=true`).

| File | Description |
|------|-------------|
| [run-pass-feedback-api.json](run-pass-feedback-api.json) | Happy path — all gates pass |
| [run-fail-missing-test.json](run-fail-missing-test.json) | Generator omits tests, evaluator fails (`max_retries=0`) |

Regenerate:

```bash
cd backend && source .venv/bin/activate
MOCK_LLM=true python -c "..."  # see README or export script in repo history
```

Or run `pytest` and inspect workspace under `backend/workspace/` after tests.
