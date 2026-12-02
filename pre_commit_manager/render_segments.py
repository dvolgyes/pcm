"""Build repository segments for rendered configurations."""

from pre_commit_manager.models import ResolvedHook
from pre_commit_manager.yamlio.repos import repo_entries

_REVLESS = frozenset({"local", "meta"})


def hook_segment(
    hook: ResolvedHook, loaded: object
) -> tuple[str, list[dict[str, object]]]:
    """Build one rendered segment comment and its repo entries."""
    also = f" (also in: {', '.join(hook.also_in)})" if hook.also_in else ""
    if hook.disabled:
        return f"# DISABLED: {hook.name} from {hook.source.value}{also}", []

    comment = f"# Source: {hook.filename} [{hook.source.value}]{also}"
    entries = repo_entries(loaded)
    for entry in entries:
        if entry.get("repo") in _REVLESS:
            _ = entry.pop("rev", None)
    return comment, entries
