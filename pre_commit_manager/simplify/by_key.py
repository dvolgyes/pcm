"""Index hook entries by repository URL and hook id."""

from pre_commit_manager.yamlio.hook_entries import hook_entries
from pre_commit_manager.yamlio.load import load_text
from pre_commit_manager.yamlio.repos import repo_entries


def hooks_by_key(content: str) -> dict[tuple[str, str], dict[str, object]]:
    """Parse YAML content and return ``{(repo_url, hook_id): hook_entry}``."""
    return {
        (str(entry["repo"]), str(hook["id"])): hook.copy()
        for entry in repo_entries(load_text(content))
        if "repo" in entry
        for hook in hook_entries(entry)
        if "id" in hook
    }
