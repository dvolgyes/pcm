"""Collect the updatable hooks of one repository."""

from pathlib import Path

from pre_commit_manager.hooks import collect_hooks
from pre_commit_manager.models import HookFile, SourceLevel


def repo_hooks(repo: Path, levels: set[SourceLevel]) -> list[HookFile]:
    """Collect the ``.yaml`` hooks of the selected repository levels."""
    dirs = {
        SourceLevel.PROJECT: repo / ".pre-commit-config.d",
        SourceLevel.LOCAL: repo / ".pre-commit-local-config.d",
    }
    return [
        hook
        for level, directory in dirs.items()
        if level in levels
        for hook in collect_hooks(directory, level)
        if not hook.is_disable
    ]
