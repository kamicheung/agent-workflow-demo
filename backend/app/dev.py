"""Local dev server with reload settings that ignore generated run artifacts."""

from __future__ import annotations

import uvicorn

# Relative to the backend/ directory uvicorn watches when started from there.
RELOAD_EXCLUDES = [
    "workspace/*",
    "**/.venv/*",
    "**/__pycache__/*",
]


def main() -> None:
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        reload_excludes=RELOAD_EXCLUDES,
    )


if __name__ == "__main__":
    main()
