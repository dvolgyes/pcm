"""Group hook files defined at several source levels."""

from pre_commit_manager.models import HookFile


def name_groups(hooks: list[HookFile]) -> list[list[HookFile]]:
    """Return same-name ``.yaml`` hook groups with at least two members.

    Each group is ordered from the most generic source level to the most specific;
    the first member is the authority.
    """
    by_name: dict[str, list[HookFile]] = {}
    for h in hooks:
        if not h.is_disable:
            by_name.setdefault(h.name, []).append(h)
    return [
        sorted(group, key=lambda h: h.source.priority_rank)
        for group in by_name.values()
        if len(group) >= 2
    ]
