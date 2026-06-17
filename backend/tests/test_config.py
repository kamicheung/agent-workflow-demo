from app.config import (
    DEFAULT_WORKSPACE_ROOT,
    PROJECT_ROOT,
    ROOT,
    Settings,
    _safe_workspace_root,
)


def test_safe_workspace_redirects_paths_inside_backend():
    assert _safe_workspace_root(ROOT / "workspace") == DEFAULT_WORKSPACE_ROOT
    assert _safe_workspace_root(ROOT / "foo") == DEFAULT_WORKSPACE_ROOT


def test_safe_workspace_keeps_project_level_workspace():
    path = (PROJECT_ROOT / "workspace").resolve()
    assert _safe_workspace_root(path) == path


def test_resolve_workspace_root_from_project_relative_path():
    assert Settings.resolve_workspace_root("workspace") == (PROJECT_ROOT / "workspace").resolve()


def test_resolve_workspace_root_rejects_backend_absolute_path():
    assert Settings.resolve_workspace_root(ROOT / "workspace") == DEFAULT_WORKSPACE_ROOT
