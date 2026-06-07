"""Implementation for the simplify CLI command."""

from pathlib import Path

import click
from loguru import logger

from pcm.command_utils import collect_all_hooks, rewrite_hook_in_file
from pcm.discovery import find_git_repos
from pcm.models import HookFile
from pcm.simplify import find_redundant_hooks, find_variant_hooks
from pcm.variants import (
    HookVariants,
    PropertyVariant,
    format_editor_content,
    format_variant_summary,
    merge_hook_entry,
    parse_editor_result,
)


def run_simplify(
    config_dir: str | None,
    root: str,
    dry_run: bool,
    recursive: bool,
) -> None:
    """Remove redundant hook files and report cross-level variants."""
    config_path = Path(config_dir) if config_dir else None
    repos = find_git_repos(Path(root), existing_only=True, recursive=recursive)
    if not repos:
        logger.warning("No git repos found.")
        return

    for repo in repos:
        _simplify_repo(repo, config_path, dry_run)


def _simplify_repo(repo: Path, config_path: Path | None, dry_run: bool) -> None:
    """Simplify one repository."""
    logger.info(f"Processing: {repo}")
    all_hooks = collect_all_hooks(repo, config_path)
    if not all_hooks:
        logger.info(f"  Skipped (no hook files): {repo}")
        return

    redundant = find_redundant_hooks(all_hooks)
    _handle_redundant_hooks(redundant, dry_run)
    variant_groups = find_variant_hooks(all_hooks)
    if not redundant and not variant_groups:
        logger.info(f"  No redundant or variant hooks in {repo}")
        return

    for authority, override, variants in variant_groups:
        _handle_variant_group(authority, override, variants, dry_run)


def _handle_redundant_hooks(redundant: list[HookFile], dry_run: bool) -> None:
    """Remove or report redundant hook files."""
    for hook in redundant:
        if dry_run:
            logger.info(
                f"  Would remove: {hook.path} "
                f"(duplicate of {hook.name} at a more generic level)"
            )
        else:
            hook.path.unlink()
            logger.info(f"  Removed: {hook.path}")


def _handle_variant_group(
    authority: HookFile, override: HookFile, variants: HookVariants, dry_run: bool
) -> None:
    """Resolve one variant group interactively or report it in dry-run."""
    logger.info(format_variant_summary(variants))
    if dry_run:
        logger.info(f"  Would need resolution: {override.path}")
        return

    resolutions = _prompt_variant_resolutions(variants)
    overall = click.prompt(
        f"    Action for {override.path.name}: "
        "[k]eep override / [m]erge to authority / [d]elete override",
        type=click.Choice(["k", "m", "d"], case_sensitive=False),
        default="k",
    )
    _apply_variant_action(authority, override, variants, resolutions, overall)


def _prompt_variant_resolutions(variants: HookVariants) -> dict[str, object]:
    """Prompt for all differing property resolutions."""
    resolutions: dict[str, object] = {}
    for prop in variants.differing_properties:
        action = click.prompt(
            f"    {prop.property_name}: [f]requent / [l]ongest / [e]dit",
            type=click.Choice(["f", "l", "e"], case_sensitive=False),
            default="f",
        )
        resolutions[prop.property_name] = _resolve_property(action, prop)
    return resolutions


def _resolve_property(action: str, prop: PropertyVariant) -> object:
    """Resolve one property variant using a prompt action."""
    if action == "f":
        return prop.most_frequent
    if action == "l":
        return prop.longest

    edited = click.edit(format_editor_content(prop))
    if not edited:
        return prop.most_frequent

    parsed = parse_editor_result(edited)
    return prop.most_frequent if parsed is None else parsed


def _apply_variant_action(
    authority: HookFile,
    override: HookFile,
    variants: HookVariants,
    resolutions: dict[str, object],
    overall: str,
) -> None:
    """Apply the selected action for a variant group."""
    if overall == "d":
        override.path.unlink()
        logger.info(f"  Deleted: {override.path}")
        return
    if overall != "m":
        return

    merged = merge_hook_entry(variants.hook_id, variants.common_properties, resolutions)
    rewrite_hook_in_file(authority.path, variants.repo_url, variants.hook_id, merged)
    override.path.unlink()
    logger.info(f"  Merged into {authority.path}, removed {override.path}")
