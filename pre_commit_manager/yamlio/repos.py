"""Extract repo entries from parsed YAML."""

from pre_commit_manager.yamlio.is_map import is_map
from pre_commit_manager.yamlio.is_seq import is_seq
from pre_commit_manager.yamlio.raw_repos import raw_repos


def repo_entries(loaded: object) -> list[dict[str, object]]:
    """Return the mapping repo entries of a parsed document."""
    entries = raw_repos(loaded)
    if not is_seq(entries):
        return []
    return [entry for entry in entries if is_map(entry)]
