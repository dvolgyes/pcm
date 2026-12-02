"""Collect hook ids from repo entries."""

from pre_commit_manager.yamlio.hook_entries import hook_entries


def hook_ids(entries: list[dict[str, object]]) -> set[str]:
    """Return the hook ids defined in repo entries."""
    return {
        str(hook["id"])
        for entry in entries
        for hook in hook_entries(entry)
        if "id" in hook
    }
