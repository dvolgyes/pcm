"""Build repository segments for rendered configurations."""

from typing import Any

from pcm.models import ResolvedHook
from pcm.yaml_entries import repo_entries_from_loaded


def hook_segment(
    hook: ResolvedHook, loaded: object
) -> tuple[str, list[dict[str, Any]]]:
    """Build one rendered segment comment and its repo entries."""
    also = f" (also in: {', '.join(hook.also_in)})" if hook.also_in else ""
    if hook.disabled:
        return f"# DISABLED: {hook.name} from {hook.source.value}{also}", []

    comment = f"# Source: {hook.filename} [{hook.source.value}]{also}"
    entries = repo_entries_from_loaded(loaded)
    for entry in entries:
        if entry.get("repo") in {"local", "meta"}:
            entry.pop("rev", None)
    return comment, entries
