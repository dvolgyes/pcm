"""Analyze the variants of one hook."""

from pre_commit_manager.variants.distinct import count_distinct
from pre_commit_manager.variants.hook_variants import HookVariants
from pre_commit_manager.variants.split import split_properties


def collect_variants(
    repo_url: str, hook_id: str, all_entries: list[dict[str, object]]
) -> HookVariants:
    """Analyze variants for a (repo_url, hook_id) across all entries."""
    entries, entry_counts = count_distinct(all_entries)
    common, differing = split_properties(all_entries)
    return HookVariants(
        repo_url=repo_url,
        hook_id=hook_id,
        entries=entries,
        entry_counts=entry_counts,
        differing_properties=differing,
        common_properties=common,
    )
