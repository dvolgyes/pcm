"""Load the hooks of one repository with progress logging."""

from pathlib import Path

from loguru import logger

from pre_commit_manager.command_utils.collect import collect_all_hooks
from pre_commit_manager.models import HookFile


def load_repo_hooks(repo: Path, config_dir: Path | None) -> list[HookFile]:
    """Log the repository, collect its hooks, and log a skip when none exist."""
    logger.info(f"Processing: {repo}")
    hooks = collect_all_hooks(repo, config_dir)
    if not hooks:
        logger.info(f"  Skipped (no hook files): {repo}")
    return hooks
