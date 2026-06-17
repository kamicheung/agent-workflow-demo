import subprocess
from pathlib import Path


def file_read(workspace: Path, relative: str) -> dict:
    path = workspace / relative
    if not path.is_file():
        return {"ok": False, "error": f"File not found: {relative}"}
    return {"ok": True, "content": path.read_text(encoding="utf-8")}


def file_write(workspace: Path, relative: str, content: str) -> dict:
    path = workspace / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return {"ok": True, "path": relative}


def run_command(workspace: Path, command: str, timeout: int = 120) -> dict:
    import os

    env = os.environ.copy()
    env["PYTHONPATH"] = str(workspace)
    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=workspace,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
        )
        return {
            "ok": result.returncode == 0,
            "exit_code": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "exit_code": -1, "stdout": "", "stderr": "timeout"}


def run_ruff(workspace: Path) -> dict:
    return run_command(workspace, "ruff check .")


def run_pytest(workspace: Path) -> dict:
    return run_command(workspace, "pytest -q")
