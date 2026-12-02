"""Render configs for discovered repositories."""

from pathlib import Path

import click
from loguru import logger

from pre_commit_manager.discovery import find_git_repos
from pre_commit_manager.render_command.repo import render_repo


def _existing_only(scan: tuple[str, ...]) -> bool:
    """Return whether to scan only prepared repos, prompting when no mode is given."""
    if scan:
        return "existing" in scan
    return click.confirm(
        "No --all or --existing-only given. Use --existing-only?", default=True
    )


def run_render(
    *,
    config_dir: str | None,
    root: str,
    scan: tuple[str, ...],
    dry_run: bool,
    recursive: bool,
) -> None:
    """Render .pre-commit-config.yaml for discovered repositories.

    Args:
        config_dir: Central hooks directory, if any.
        root: Directory to scan for git repositories.
        scan: Requested scan modes, ``"all"`` and/or ``"existing"``.
        dry_run: Print configs instead of writing them.
        recursive: Include nested git repositories.
    """
    config_path = Path(config_dir) if config_dir else None
    repos = find_git_repos(
        Path(root), existing_only=_existing_only(scan), recursive=recursive
    )
    if not repos:
        logger.warning("No git repos found.")
        return

    for repo in repos:
        render_repo(repo, config_path, dry_run=dry_run)
