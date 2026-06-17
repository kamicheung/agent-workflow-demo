import re
from pathlib import Path

import yaml

from app.config import get_settings


def load_yaml(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict):
        raise ValueError(f"Expected mapping in {path}")
    return data


def load_recipe(recipe_id: str = "fastapi_feature_v1") -> dict:
    path = get_settings().recipes_dir / f"{recipe_id}.yaml"
    if not path.is_file():
        raise FileNotFoundError(f"Recipe not found: {recipe_id}")
    return load_yaml(path)


def validate_policy_schema(policy: dict) -> list[str]:
    schema_path = get_settings().policies_dir / "policy_schema_v1.yaml"
    schema = load_yaml(schema_path)
    errors: list[str] = []
    for field in schema.get("required_fields", []):
        if field not in policy:
            errors.append(f"missing required field: {field}")
    kind = policy.get("kind")
    if kind and kind not in schema.get("allowed_kinds", []):
        errors.append(f"invalid kind: {kind}")
    return errors


def load_policy(policy_id: str) -> dict:
    path = get_settings().policies_dir / f"{policy_id}.yaml"
    if not path.is_file():
        raise FileNotFoundError(f"Policy not found: {policy_id}")
    policy = load_yaml(path)
    errors = validate_policy_schema(policy)
    if errors:
        raise ValueError(f"Policy schema invalid for {policy_id}: {errors}")
    return policy


def load_recipe_policies(recipe: dict) -> list[dict]:
    return [load_policy(pid) for pid in recipe.get("policies", [])]


def policy_check_files(workspace: Path, policies: list[dict]) -> list[dict]:
    """Run architecture + code quality rules against workspace files."""
    checks: list[dict] = []
    py_files = list(workspace.rglob("*.py"))

    for policy in policies:
        policy_id = policy.get("id", "unknown")
        rules = policy.get("rules", {})
        blocked = rules.get("blocked_patterns") or policy.get("command_policy", {}).get(
            "blocked_patterns", []
        )

        for pattern in blocked:
            regex = re.compile(pattern)
            for py_file in py_files:
                try:
                    content = py_file.read_text(encoding="utf-8")
                except OSError:
                    continue
                if regex.search(content):
                    checks.append(
                        {
                            "id": f"policy_{policy_id}_blocked_pattern",
                            "status": "failed",
                            "detail": f"Pattern {pattern} found in {py_file.relative_to(workspace)}",
                        }
                    )

        if rules.get("require_pydantic_model"):
            has_model = any("BaseModel" in f.read_text(encoding="utf-8") for f in py_files if f.is_file())
            checks.append(
                {
                    "id": f"policy_{policy_id}_pydantic_model",
                    "status": "passed" if has_model else "failed",
                    "detail": None if has_model else "No Pydantic BaseModel found",
                }
            )

        if rules.get("require_router_or_app"):
            combined = "\n".join(
                f.read_text(encoding="utf-8") for f in py_files if f.is_file()
            )
            ok = "FastAPI" in combined and ("/feedback" in combined or "@app." in combined)
            checks.append(
                {
                    "id": f"policy_{policy_id}_router",
                    "status": "passed" if ok else "failed",
                    "detail": None if ok else "FastAPI route not found",
                }
            )

        if rules.get("require_test_directory"):
            ok = (workspace / "tests").is_dir() and any((workspace / "tests").glob("test_*.py"))
            checks.append(
                {
                    "id": f"policy_{policy_id}_tests",
                    "status": "passed" if ok else "failed",
                    "detail": None if ok else "No tests/test_*.py files",
                }
            )

    return checks
