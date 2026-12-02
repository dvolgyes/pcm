"""Test update-command YAML normalization."""

from pathlib import Path

from pre_commit_manager.update_command import run_update

_REMOTE_HOOK = (
    "- repo: https://github.com/example/hooks\n"
    "  rev: v1.0.0\n"
    "  hooks:\n"
    "  - id: example\n"
)
_LOCAL_HOOK = "- repo: local\n  hooks:\n  - id: example\n"


def _current_tag(repo_url: str) -> str:
    """Return the fixture's current release tag."""
    _ = repo_url
    return "v1.0.0"


def _write_hook(directory: Path, filename: str, content: str) -> Path:
    """Write one hook fixture and return its path."""
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / filename
    _ = path.write_text(content, encoding="utf-8")
    return path


def test_update_all_normalizes_every_selected_source(tmp_path: Path) -> None:
    """Add document starts even when revisions require no update."""
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    central = tmp_path / "central"
    central_hook = _write_hook(central, "100_central.yaml", _REMOTE_HOOK)
    project_hook = _write_hook(
        repo / ".pre-commit-config.d", "200_project.yaml", _REMOTE_HOOK
    )
    local_hook = _write_hook(
        repo / ".pre-commit-local-config.d", "300_local.yaml", _LOCAL_HOOK
    )

    run_update(
        config_dir=str(central),
        root=str(repo),
        levels=("all",),
        dry_run=False,
        recursive=False,
        fetch_latest_tag=_current_tag,
    )

    for hook_file in (central_hook, project_hook, local_hook):
        assert hook_file.read_text(encoding="utf-8").startswith("---\n")


def test_update_dry_run_does_not_add_document_start(tmp_path: Path) -> None:
    """Report normalization without changing selected source files."""
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    project_hook = _write_hook(
        repo / ".pre-commit-config.d", "200_project.yaml", _REMOTE_HOOK
    )

    run_update(
        config_dir=None,
        root=str(repo),
        levels=("project",),
        dry_run=True,
        recursive=False,
        fetch_latest_tag=_current_tag,
    )

    assert project_hook.read_text(encoding="utf-8") == _REMOTE_HOOK
