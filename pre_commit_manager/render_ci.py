"""Collect CI settings for rendered configurations."""

from pre_commit_manager.yamlio.is_map import is_map
from pre_commit_manager.yamlio.is_seq import is_seq


def add_ci_skip_entries(skips: dict[str, None], loaded: object) -> None:
    """Accumulate ``ci.skip`` entries of a hook file in first-seen render order."""
    ci = loaded.get("ci") if is_map(loaded) else None
    items = ci.get("skip") if is_map(ci) else None
    if is_seq(items):
        for item in items:
            _ = skips.setdefault(str(item), None)
