"""Extract hook entries from one repo entry."""

from collections.abc import Mapping

from pre_commit_manager.yamlio.is_map import is_map
from pre_commit_manager.yamlio.is_seq import is_seq


def hook_entries(entry: Mapping[str, object]) -> list[dict[str, object]]:
    """Return the mapping hook entries of one repo entry."""
    hooks = entry.get("hooks", [])
    if not is_seq(hooks):
        return []
    return [hook for hook in hooks if is_map(hook)]
