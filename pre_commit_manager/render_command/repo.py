"""Render the config of one repository."""

from pathlib import Path

from loguru import logger

from pre_commit_manager.command_utils import load_repo_hooks
from pre_commit_manager.hooks import validate_hooks
from pre_commit_manager.models import HookFile, ResolvedHook
from pre_commit_manager.render_command.output import emit_render
from pre_commit_manager.renderer import render_hooks
from pre_commit_manager.resolver import resolve_hooks


def _is_valid(hooks: list[HookFile], repo: Path) -> bool:
    """Validate hooks and log failures instead of aborting the command."""
    try:
        validate_hooks(hooks)
    except ValueError as e:
        logger.error(f"  Validation error in {repo}: {e}")
        return False
    return True


def _log_resolved(resolved: list[ResolvedHook]) -> None:
    """Log resolved hook status lines."""
    for hook in resolved:
        status = "disabled" if hook.disabled else f"active ({hook.source.value})"
        also = f" [also in: {', '.join(hook.also_in)}]" if hook.also_in else ""
        logger.info(f"  {hook.name}: {status}{also}")


def render_repo(repo: Path, config_dir: Path | None, *, dry_run: bool) -> None:
    """Render one repository if it has valid hook files."""
    hooks = load_repo_hooks(repo, config_dir)
    if not hooks or not _is_valid(hooks, repo):
        return

    resolved = resolve_hooks(hooks)
    _log_resolved(resolved)
    emit_render(repo, render_hooks(resolved), dry_run=dry_run)
