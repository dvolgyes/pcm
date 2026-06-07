"""Shared helpers for CLI command implementations."""

import io
from pathlib import Path
from typing import Any

from loguru import logger
from ruamel.yaml import YAML

from pcm.hooks import collect_hooks
from pcm.models import HookFile, SourceLevel
from pcm.yaml_entries import repo_entries_from_loaded


def collect_all_hooks(repo: Path, config_dir: Path | None) -> list[HookFile]:
    """Collect hooks from all source levels for a repository."""
    all_hooks: list[HookFile] = []
    if config_dir:
        all_hooks.extend(collect_hooks(config_dir, SourceLevel.CENTRAL))
    all_hooks.extend(collect_hooks(repo / ".pre-commit-config.d", SourceLevel.PROJECT))
    all_hooks.extend(
        collect_hooks(repo / ".pre-commit-local-config.d", SourceLevel.LOCAL)
    )
    return all_hooks


def ensure_local_in_gitignore(repo: Path) -> None:
    """Auto-add .pre-commit-local-config.d/ to .gitignore if missing."""
    gitignore = repo / ".gitignore"
    entry = ".pre-commit-local-config.d/"
    if gitignore.is_file():
        content = gitignore.read_text()
        if entry in content:
            return
        gitignore.write_text(_append_gitignore_entry(content, entry))
    else:
        gitignore.write_text(entry + "\n")
    logger.info(f"Added {entry} to {gitignore}")


def rewrite_hook_in_file(
    file_path: Path, repo_url: str, hook_id: str, new_entry: dict[str, Any]
) -> None:
    """Rewrite a specific hook entry in a YAML file with a new entry dict."""
    yaml = YAML()
    data = yaml.load(file_path.read_text())
    if data is None:
        return

    for entry in repo_entries_from_loaded(data):
        if str(entry.get("repo", "")) == repo_url:
            _replace_hook_entry(entry.get("hooks", []), hook_id, new_entry)

    buf = io.StringIO()
    yaml.dump(data, buf)
    file_path.write_text(buf.getvalue())


def _append_gitignore_entry(content: str, entry: str) -> str:
    """Return gitignore content with entry appended on its own line."""
    if not content.endswith("\n"):
        content += "\n"
    return content + entry + "\n"


def _replace_hook_entry(hooks: object, hook_id: str, new_entry: dict[str, Any]) -> None:
    """Replace one matching hook entry in a hooks list."""
    if not isinstance(hooks, list):
        return

    for index, hook in enumerate(hooks):
        if isinstance(hook, dict) and str(hook.get("id", "")) == hook_id:
            hooks[index] = new_entry
            return
