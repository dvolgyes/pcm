"""Core hook resolution algorithm."""

from pre_commit_manager.models import HookFile, ResolvedHook


def resolve_hooks(hooks: list[HookFile]) -> list[ResolvedHook]:
    """Resolve layered hook files into final list, sorted by priority.

    Processing order: Central → Project → Local.
    Higher levels override or disable lower levels.
    A .yaml at a higher level re-enables a previously disabled hook.
    """
    # Group by name
    by_name: dict[str, list[HookFile]] = {}
    for h in hooks:
        by_name.setdefault(h.name, []).append(h)

    resolved: list[ResolvedHook] = []
    for name, group in by_name.items():
        # Sort by source priority_rank (Central=0, Project=1, Local=2)
        group.sort(key=lambda h: h.source.priority_rank)

        # Walk through levels, last one wins
        winner: HookFile = group[0]
        for h in group[1:]:
            winner = h

        # Determine other sources
        all_sources = [h.source.value for h in group]
        also_in = [s for s in all_sources if s != winner.source.value]

        resolved.append(
            ResolvedHook(
                name=name,
                priority=winner.priority,
                source=winner.source,
                filename=winner.path.name,
                yaml_content=winner.content,
                disabled=winner.is_disable,
                also_in=also_in,
            )
        )

    # Sort by priority ascending
    resolved.sort(key=lambda r: r.priority)
    return resolved
