"""Simplify hook files of discovered repositories."""

from pathlib import Path

from loguru import logger

from pre_commit_manager.command_utils import load_repo_hooks
from pre_commit_manager.discovery import find_git_repos
from pre_commit_manager.simplify import find_redundant_hooks, find_variant_hooks
from pre_commit_manager.simplify_command.redundant import remove_redundant
from pre_commit_manager.simplify_command.variant import resolve_variant


def _simplify_repo(repo: Path, config_dir: Path | None, *, dry_run: bool) -> None:
    """Simplify one repository."""
    hooks = load_repo_hooks(repo, config_dir)
    if not hooks:
        return

    redundant = find_redundant_hooks(hooks)
    remove_redundant(redundant, dry_run=dry_run)
    groups = find_variant_hooks(hooks)
    if not redundant and not groups:
        logger.info(f"  No redundant or variant hooks in {repo}")

    for authority, override, variants in groups:
        resolve_variant(authority, override, variants, dry_run=dry_run)


def run_simplify(
    *, config_dir: str | None, root: str, dry_run: bool, recursive: bool
) -> None:
    """Remove redundant hook files and resolve cross-level variants."""
    config_path = Path(config_dir) if config_dir else None
    repos = find_git_repos(Path(root), existing_only=True, recursive=recursive)
    if not repos:
        logger.warning("No git repos found.")
        return

    for repo in repos:
        _simplify_repo(repo, config_path, dry_run=dry_run)
