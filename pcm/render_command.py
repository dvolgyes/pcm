"""Implementation for the render CLI command."""

from pathlib import Path

import click
from loguru import logger

from pcm.command_utils import collect_all_hooks, ensure_local_in_gitignore
from pcm.discovery import find_git_repos
from pcm.hooks import validate_hooks
from pcm.models import HookFile, ResolvedHook
from pcm.renderer import render_hooks, write_config
from pcm.resolver import resolve_hooks


def run_render(
    config_dir: str | None,
    root: str,
    scan_all: bool,
    existing_only: bool,
    dry_run: bool,
    recursive: bool,
) -> None:
    """Render .pre-commit-config.yaml for discovered repositories."""
    root_path = Path(root)
    config_path = Path(config_dir) if config_dir else None
    scan_all, existing_only = _resolve_scan_mode(scan_all, existing_only)

    repos = find_git_repos(root_path, existing_only=existing_only, recursive=recursive)
    if not repos:
        logger.warning("No git repos found.")
        return

    for repo in repos:
        _render_repo(repo, config_path, dry_run)


def _resolve_scan_mode(scan_all: bool, existing_only: bool) -> tuple[bool, bool]:
    """Return render scan flags, prompting when neither mode was requested."""
    if scan_all or existing_only:
        return scan_all, existing_only

    use_existing = click.confirm(
        "No --all or --existing-only given. Use --existing-only?", default=True
    )
    return not use_existing, use_existing


def _render_repo(repo: Path, config_path: Path | None, dry_run: bool) -> None:
    """Render one repository if it has hook files."""
    logger.info(f"Processing: {repo}")
    all_hooks = collect_all_hooks(repo, config_path)
    if not all_hooks:
        logger.info(f"  Skipped (no hook files): {repo}")
        return

    if not _hooks_are_valid(all_hooks, repo):
        return

    resolved = resolve_hooks(all_hooks)
    _log_resolved_hooks(resolved)
    output = render_hooks(resolved)
    _write_or_show_render(repo, output, dry_run)


def _hooks_are_valid(all_hooks: list[HookFile], repo: Path) -> bool:
    """Validate hooks and log failures instead of aborting the command."""
    try:
        validate_hooks(all_hooks)
    except ValueError as e:
        logger.error(f"  Validation error in {repo}: {e}")
        return False
    return True


def _log_resolved_hooks(resolved: list[ResolvedHook]) -> None:
    """Log resolved hook status lines."""
    for hook in resolved:
        status = "disabled" if hook.disabled else f"active ({hook.source.value})"
        also = f" [also in: {', '.join(hook.also_in)}]" if hook.also_in else ""
        logger.info(f"  {hook.name}: {status}{also}")


def _write_or_show_render(repo: Path, output: str, dry_run: bool) -> None:
    """Write render output or emit it for dry-run."""
    target = repo / ".pre-commit-config.yaml"
    if dry_run:
        click.echo(f"--- {target} ---")
        click.echo(output)
        return

    write_config(target, output)
    ensure_local_in_gitignore(repo)
    logger.info(f"  Wrote: {target}")
