"""The check-install command."""

from pathlib import Path

import click
from loguru import logger

from pre_commit_manager.checker import check_pre_commit_installed
from pre_commit_manager.commands import options
from pre_commit_manager.discovery import find_git_repos


@click.command("check-install")
@options.root
@options.recursive
def check_install(*, root: str, recursive: bool) -> None:
    """Check which repos have pre-commit installed."""
    repos = find_git_repos(Path(root), recursive=recursive)
    if not repos:
        logger.warning("No git repos found.")
        return

    for repo in repos:
        status = "installed" if check_pre_commit_installed(repo) else "MISSING"
        logger.info(f"{repo}: pre-commit hook {status}")
