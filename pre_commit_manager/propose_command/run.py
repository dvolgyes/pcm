"""Propose promoting common hooks of discovered repositories."""

from pathlib import Path

from loguru import logger

from pre_commit_manager.discovery import find_git_repos
from pre_commit_manager.propose import find_hook_proposals
from pre_commit_manager.propose_command.contents import collect_repo_contents
from pre_commit_manager.propose_command.group import decide_group


def run_propose(
    *,
    config_dir: str,
    root: str,
    recursive: bool,
    accept_all: bool,
    min_count: int,
    merge_variants: bool,
) -> None:
    """Propose promoting common hooks to central config.

    Args:
        config_dir: Central hooks directory that receives proposal files.
        root: Directory to scan for git repositories.
        recursive: Include nested git repositories.
        accept_all: Accept every proposal and the most frequent variant values.
        min_count: Minimum number of repositories that must contain a hook.
        merge_variants: Merge differing hook variants into one entry.
    """
    repos = find_git_repos(Path(root), recursive=recursive)
    if not repos:
        logger.warning("No git repos found.")
        return

    contents = collect_repo_contents(repos)
    if not contents:
        logger.info("No hook content found in any repo.")
        return

    groups = find_hook_proposals(contents, Path(config_dir), min_count=min_count)
    if not groups:
        logger.info("No proposals found.")
        return

    for number, group in enumerate(groups, 1):
        decide_group(
            number, group, accept_all=accept_all, merge_variants=merge_variants
        )
