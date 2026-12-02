"""Update hook revisions for discovered repositories."""

from pathlib import Path

from loguru import logger

from pre_commit_manager.discovery import find_git_repos
from pre_commit_manager.hooks import collect_hooks
from pre_commit_manager.models import SourceLevel
from pre_commit_manager.update_command.fetch import FetchLatestTag
from pre_commit_manager.update_command.levels import selected_levels
from pre_commit_manager.update_command.repo_hooks import repo_hooks
from pre_commit_manager.update_command.session import UpdateSession


def run_update(
    *,
    config_dir: str | None,
    root: str,
    levels: tuple[str, ...],
    dry_run: bool,
    recursive: bool,
    fetch_latest_tag: FetchLatestTag,
) -> None:
    """Update rev fields to latest tags in selected hook levels.

    Central hooks are processed once, not per repository.

    Args:
        config_dir: Central hooks directory, if any.
        root: Directory to scan for git repositories.
        levels: Level names to update: ``all``, ``central``, ``project``, ``local``.
            No names selects all levels.
        dry_run: Report updates without writing files.
        recursive: Include nested git repositories.
        fetch_latest_tag: Latest-tag lookup for a repository URL.
    """
    selected = selected_levels(levels)
    repos = find_git_repos(Path(root), recursive=recursive)
    if not repos:
        logger.warning("No git repos found.")
        return

    session = UpdateSession(fetch=fetch_latest_tag, dry_run=dry_run)
    if SourceLevel.CENTRAL in selected and config_dir:
        logger.info(f"Updating central hooks: {config_dir}")
        central = collect_hooks(Path(config_dir), SourceLevel.CENTRAL)
        session.process([hook for hook in central if not hook.is_disable])

    for repo in repos:
        logger.info(f"Processing: {repo}")
        hooks = repo_hooks(repo, selected)
        if hooks:
            session.process(hooks)
        else:
            logger.info(f"  No hook files to update in {repo}")
