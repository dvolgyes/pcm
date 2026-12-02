"""Check hook ids of one repo entry."""

from pre_commit_manager.yamlio.is_map import is_map
from pre_commit_manager.yamlio.is_seq import is_seq


def check_hook_ids(filename: str, repo: str, hooks: object) -> list[str]:
    """Return hook id schema violations for one repo entry."""
    if not is_seq(hooks):
        return [f"{filename}: repo {repo!r} 'hooks' must be a list"]

    return [
        f"{filename}: repo {repo!r} hook {hook_index} missing required key 'id'"
        for hook_index, hook in enumerate(hooks)
        if not is_map(hook) or "id" not in hook
    ]
