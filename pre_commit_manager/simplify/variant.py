"""Find hook files that differ from a more generic source level."""

from pre_commit_manager.models import HookFile
from pre_commit_manager.simplify.by_key import hooks_by_key
from pre_commit_manager.simplify.groups import name_groups
from pre_commit_manager.simplify.normalize import normalize
from pre_commit_manager.variants import HookVariants, collect_variants


def _pair_variants(authority: HookFile, override: HookFile) -> list[HookVariants]:
    """Return the differing hooks that both files define."""
    reference = hooks_by_key(authority.content)
    changed = hooks_by_key(override.content)
    variants = [
        collect_variants(url, hook_id, [entry, changed[(url, hook_id)]])
        for (url, hook_id), entry in reference.items()
        if (url, hook_id) in changed
    ]
    return [v for v in variants if v.differing_properties]


def find_variant_hooks(
    hooks: list[HookFile],
) -> list[tuple[HookFile, HookFile, HookVariants]]:
    """Find hooks with same name but different content across source levels.

    Returns (authority, override, variants) tuples where authority is the more
    generic source level and override is the more specific one.
    Only includes pairs where content differs (exact duplicates are handled
    by find_redundant_hooks).
    """
    results: list[tuple[HookFile, HookFile, HookVariants]] = []
    for authority, *overrides in name_groups(hooks):
        reference = normalize(authority.content)
        for override in overrides:
            if normalize(override.content) != reference:
                results.extend(
                    (authority, override, v)
                    for v in _pair_variants(authority, override)
                )
    return results
