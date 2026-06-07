"""Helpers for pre-commit YAML repo entries."""

from collections.abc import Mapping
from typing import Any, cast


def repo_entries_object(loaded: object) -> object:
    """Return the raw repo entries object from supported YAML shapes."""
    if isinstance(loaded, list):
        return loaded
    if isinstance(loaded, Mapping):
        return loaded.get("repos", [])
    return []


def repo_entries_from_loaded(loaded: object) -> list[dict[str, Any]]:
    """Return mapping repo entries from supported YAML shapes."""
    entries = repo_entries_object(loaded)
    if not isinstance(entries, list):
        return []
    return [
        cast("dict[str, Any]", entry) for entry in entries if isinstance(entry, dict)
    ]


def hook_entries_from_repo(entry: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Return mapping hook entries from one repo entry."""
    hooks = entry.get("hooks", [])
    if not isinstance(hooks, list):
        return []
    return [cast("dict[str, Any]", hook) for hook in hooks if isinstance(hook, dict)]


def is_repos_mapping(loaded: object) -> bool:
    """Return whether loaded YAML uses a top-level repos mapping."""
    return isinstance(loaded, Mapping) and "repos" in loaded
