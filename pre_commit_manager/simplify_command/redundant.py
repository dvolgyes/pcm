"""Remove redundant hook files."""

from loguru import logger

from pre_commit_manager.models import HookFile


def remove_redundant(redundant: list[HookFile], *, dry_run: bool) -> None:
    """Remove redundant hook files, or report them in dry-run mode."""
    for hook in redundant:
        if dry_run:
            logger.info(
                f"  Would remove: {hook.path} "
                + f"(duplicate of {hook.name} at a more generic level)"
            )
        else:
            hook.path.unlink()
            logger.info(f"  Removed: {hook.path}")
