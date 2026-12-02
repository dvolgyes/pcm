"""Find hook files that duplicate a more generic source level."""

from pre_commit_manager.models import HookFile
from pre_commit_manager.simplify.groups import name_groups
from pre_commit_manager.simplify.normalize import normalize


def find_redundant_hooks(hooks: list[HookFile]) -> list[HookFile]:
    """Find hooks that duplicate a more generic (lower-rank) source.

    A local hook identical to a project hook is redundant.
    A project hook identical to a central hook is redundant.
    Comparison ignores whitespace differences.
    DISABLE files are not considered for deduplication.
    """
    redundant: list[HookFile] = []
    for authority, *overrides in name_groups(hooks):
        reference = normalize(authority.content)
        redundant.extend(h for h in overrides if normalize(h.content) == reference)
    return redundant
