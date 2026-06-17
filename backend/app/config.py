from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[1]
APP_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = ROOT.parent
DEFAULT_WORKSPACE_ROOT = (PROJECT_ROOT / "workspace").resolve()


def _safe_workspace_root(path: Path) -> Path:
    """Run artifacts must live outside backend/ so uvicorn --reload is not triggered."""
    resolved = path.resolve()
    try:
        resolved.relative_to(ROOT)
    except ValueError:
        return resolved
    return DEFAULT_WORKSPACE_ROOT


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    workspace_root: Path = DEFAULT_WORKSPACE_ROOT
    mock_llm: bool = False
    log_level: str = "info"
    max_retries: int = 1

    @field_validator("workspace_root", mode="before")
    @classmethod
    def resolve_workspace_root(cls, value: str | Path | None) -> Path:
        if value is None or value == "":
            return DEFAULT_WORKSPACE_ROOT
        path = Path(value)
        if not path.is_absolute():
            path = (PROJECT_ROOT / path).resolve()
        return _safe_workspace_root(path)

    @property
    def policies_dir(self) -> Path:
        return APP_ROOT / "policies"

    @property
    def recipes_dir(self) -> Path:
        return APP_ROOT / "recipes"

    @property
    def templates_dir(self) -> Path:
        return APP_ROOT / "templates"


@lru_cache
def get_settings() -> Settings:
    return Settings()
