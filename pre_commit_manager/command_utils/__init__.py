"""Shared helpers for CLI command implementations."""

from pre_commit_manager.command_utils.collect import collect_all_hooks
from pre_commit_manager.command_utils.gitignore import ensure_local_in_gitignore
from pre_commit_manager.command_utils.repo_hooks import load_repo_hooks
from pre_commit_manager.command_utils.rewrite import rewrite_hook_in_file

__all__ = [
    "collect_all_hooks",
    "ensure_local_in_gitignore",
    "load_repo_hooks",
    "rewrite_hook_in_file",
]
