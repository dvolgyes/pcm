"""Find and remove redundant hook files across source levels."""

from pcm.models import HookFile


def _normalize_content(content: str) -> str:
    """Normalize whitespace for content comparison."""
    return " ".join(content.split())


def find_redundant_hooks(hooks: list[HookFile]) -> list[HookFile]:
    """Find hooks that duplicate a more generic (lower-rank) source.

    A local hook identical to a project hook is redundant.
    A project hook identical to a central hook is redundant.
    Comparison ignores whitespace differences.
    DISABLE files are not considered for deduplication.
    """
    # Group by name, only yaml files
    by_name: dict[str, list[HookFile]] = {}
    for h in hooks:
        if not h.is_disable:
            by_name.setdefault(h.name, []).append(h)

    redundant: list[HookFile] = []
    for group in by_name.values():
        if len(group) < 2:
            continue
        # Sort by priority_rank: central=0, project=1, local=2
        group.sort(key=lambda h: h.source.priority_rank)

        # The most generic (lowest rank) is the authority
        authority = group[0]
        authority_normalized = _normalize_content(authority.content)

        for h in group[1:]:
            if _normalize_content(h.content) == authority_normalized:
                redundant.append(h)

    return redundant
