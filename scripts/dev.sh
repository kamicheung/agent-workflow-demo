#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"

cd "$ROOT/backend"
if [ ! -d .venv ]; then
  python3.12 -m venv .venv || python3 -m venv .venv
fi
source .venv/bin/activate
pip install -e ".[dev]" -q
pytest -q

echo "Starting API on :8000 (MOCK_LLM=true)..."
export MOCK_LLM=true
export WORKSPACE_ROOT="$ROOT/workspace"
harness-dev &
API_PID=$!

cd "$ROOT/frontend"
if [ ! -d node_modules ]; then npm install; fi
echo "Starting UI on :3000..."
npm run dev &
UI_PID=$!

trap "kill $API_PID $UI_PID 2>/dev/null" EXIT
wait
