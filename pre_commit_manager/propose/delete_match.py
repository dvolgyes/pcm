"""Delete one hook from a YAML file when it matches a reference."""

from collections.abc import Mapping
from pathlib import Path

from pre_commit_manager.propose.delete import delete_hook_from_file
from pre_commit_manager.variants.match import is_perfect_match
from pre_commit_manager.yamlio.hook_entries import hook_entries
from pre_commit_manager.yamlio.load import load_text
from pre_commit_manager.yamlio.repos import repo_entries


def _matching_hook(
    entries: list[dict[str, object]], repo_url: str, hook_id: str
) -> dict[str, object] | None:
    """Return the first hook entry with repo URL and hook id."""
    return next(
        (
            hook
            for entry in entries
            if str(entry.get("repo", "")) == repo_url
            for hook in hook_entries(entry)
            if str(hook.get("id", "")) == hook_id
        ),
        None,
    )


def delete_hook_if_matches(
    file_path: Path, repo_url: str, hook_id: str, reference: Mapping[str, object]
) -> bool:
    """Delete a hook from a file only if it matches reference, ignoring key order.

    Returns:
        Whether the hook was deleted.
    """
    if not file_path.is_file():
        return False

    entries = repo_entries(load_text(file_path.read_text(encoding="utf-8")))
    hook = _matching_hook(entries, repo_url, hook_id)
    if hook is None or not is_perfect_match(dict(hook), reference):
        return False
    return delete_hook_from_file(file_path, repo_url, hook_id)
