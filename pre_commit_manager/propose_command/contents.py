"""Collect hook sources of repositories."""

from pathlib import Path

from pre_commit_manager.hooks import collect_hooks
from pre_commit_manager.models import SourceLevel


def _repo_contents(repo: Path) -> list[tuple[str, Path]]:
    """Return ``(YAML content, path)`` of project, local, and rendered config files."""
    contents = [
        (hook.content, hook.path)
        for directory, level in (
            (repo / ".pre-commit-config.d", SourceLevel.PROJECT),
            (repo / ".pre-commit-local-config.d", SourceLevel.LOCAL),
        )
        for hook in collect_hooks(directory, level)
        if not hook.is_disable
    ]
    config_file = repo / ".pre-commit-config.yaml"
    if config_file.is_file():
        contents.append((config_file.read_text(encoding="utf-8"), config_file))
    return contents


def collect_repo_contents(repos: list[Path]) -> dict[str, list[tuple[str, Path]]]:
    """Return hook sources by repository; repositories without sources are left out."""
    contents = {str(repo): _repo_contents(repo) for repo in repos}
    return {repo: items for repo, items in contents.items() if items}
