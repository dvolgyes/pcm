"""Collect hooks from every source level of a repository."""

from pathlib import Path

from pre_commit_manager.hooks import collect_hooks
from pre_commit_manager.models import HookFile, SourceLevel


def collect_all_hooks(repo: Path, config_dir: Path | None) -> list[HookFile]:
    """Collect hooks from all source levels for a repository."""
    all_hooks: list[HookFile] = []
    if config_dir:
        all_hooks.extend(collect_hooks(config_dir, SourceLevel.CENTRAL))
    all_hooks.extend(collect_hooks(repo / ".pre-commit-config.d", SourceLevel.PROJECT))
    all_hooks.extend(
        collect_hooks(repo / ".pre-commit-local-config.d", SourceLevel.LOCAL)
    )
    return all_hooks
