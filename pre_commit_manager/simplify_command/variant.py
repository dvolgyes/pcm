"""Resolve one variant hook group."""

from loguru import logger

from pre_commit_manager.choose import choose
from pre_commit_manager.command_utils import rewrite_hook_in_file
from pre_commit_manager.models import HookFile
from pre_commit_manager.variants import (
    HookVariants,
    format_variant_summary,
    merge_hook_entry,
)
from pre_commit_manager.variants.prompt import prompt_resolutions

_OPTIONS = "[k] keep override / [m] merge to authority / [d] delete override"


def _apply(
    pair: tuple[HookFile, HookFile],
    variants: HookVariants,
    resolutions: dict[str, object],
    action: str,
) -> None:
    """Apply the selected action to an (authority, override) pair.

    ``k`` keeps the override unchanged.
    """
    authority, override = pair
    if action == "d":
        override.path.unlink()
        logger.info(f"  Deleted: {override.path}")
    elif action == "m":
        merged = merge_hook_entry(
            variants.hook_id, variants.common_properties, resolutions
        )
        rewrite_hook_in_file(
            authority.path, variants.repo_url, variants.hook_id, merged
        )
        override.path.unlink()
        logger.info(f"  Merged into {authority.path}, removed {override.path}")


def resolve_variant(
    authority: HookFile,
    override: HookFile,
    variants: HookVariants,
    *,
    dry_run: bool,
) -> None:
    """Resolve one variant group interactively or report it in dry-run mode."""
    logger.info(format_variant_summary(variants))
    if dry_run:
        logger.info(f"  Would need resolution: {override.path}")
        return

    resolutions = prompt_resolutions(variants)
    action = choose(
        f"    Action for {override.path.name}: {_OPTIONS}", ("k", "m", "d"), default="k"
    )
    _apply((authority, override), variants, resolutions, action)
